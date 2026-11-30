import os
import time
from datetime import datetime, timezone
from fastapi import FastAPI, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import inspect, text
from app.config import settings
from app.database import engine, Base, SessionLocal
from app.models import User, Case, CaseMaster, ComplainantDetails, Accused, ActSectionAssociation, GraphNode, GraphEdge, EvidenceFile
from app.auth.security import get_password_hash, require_role
from app.services.fir_service import FIRService
from app.services.graph_service import knowledge_graph
from app.services.ingestion_service import IngestionService
from app.services.synthetic_data_generator import (
    SYNTHETIC_FIRS,
    CDR_RECORDS,
    BANK_RECORDS,
    BANK_ACCOUNT_HOLDERS,
    CELL_TOWER_LOCATIONS,
    SURVEILLANCE_REPORTS,
)
from app.api import (
    auth_routes, case_routes, ingestion_routes, entity_routes,
    graph_routes, analytics_routes, timeline_routes, query_routes,
    audit_routes, report_routes
)

from contextlib import asynccontextmanager

# Initialize Database Schema
Base.metadata.create_all(bind=engine)

# Lightweight schema migrations for existing SQLite databases
with engine.begin() as connection:
    insp = inspect(connection)
    existing_tables = set(insp.get_table_names())
    
    if "audit_logs" in existing_tables:
        audit_columns = {column["name"] for column in insp.get_columns("audit_logs")}
        if "hash_payload" not in audit_columns:
            connection.execute(text("ALTER TABLE audit_logs ADD COLUMN hash_payload TEXT"))
            
    if "evidence_files" in existing_tables:
        ev_columns = {column["name"] for column in insp.get_columns("evidence_files")}
        if "file_hash" not in ev_columns:
            connection.execute(text("ALTER TABLE evidence_files ADD COLUMN file_hash TEXT"))
        if "uploaded_by_id" not in ev_columns:
            connection.execute(text("ALTER TABLE evidence_files ADD COLUMN uploaded_by_id INTEGER"))
        if "extraction_summary_json" not in ev_columns:
            connection.execute(text("ALTER TABLE evidence_files ADD COLUMN extraction_summary_json TEXT"))

    if "users" in existing_tables:
        user_columns = {column["name"] for column in insp.get_columns("users")}
        if "failed_login_attempts" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN failed_login_attempts INTEGER DEFAULT 0"))
        if "locked_until" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN locked_until TIMESTAMP"))

    if "cases" in existing_tables:
        case_columns = {column["name"] for column in insp.get_columns("cases")}
        if "priority" not in case_columns:
            connection.execute(text("ALTER TABLE cases ADD COLUMN priority VARCHAR(20) DEFAULT 'High'"))

# Seed Database and Persistent Knowledge Graph on Startup
def startup_event():
    db = SessionLocal()
    try:
        # Reset in-memory knowledge graph projection
        knowledge_graph.clear()

        # 1. Load persistent knowledge graph from database
        load_stats = knowledge_graph.load_from_db(db)

        # 2. Demonstration Users Policy
        # In production, default demo accounts ('admin123', 'investigator123') are strictly DISABLED.
        is_production = getattr(settings, "ENVIRONMENT", "development").lower() == "production"
        seed_demo_flag = os.getenv("SEED_DEMO_DATA", "").lower()
        should_seed_demo = seed_demo_flag == "true" if is_production else (seed_demo_flag != "false")

        if should_seed_demo:
            if db.query(User).count() == 0:
                demo_users = [
                    User(
                        username="investigator",
                        email="investigator@police.kar.gov.in",
                        hashed_password=get_password_hash("investigator123"),
                        full_name="Sub-Inspector Ramesh K.",
                        badge_number="KAR-POL-8821",
                        role="Investigator"
                    ),
                    User(
                        username="supervisor",
                        email="supervisor@police.kar.gov.in",
                        hashed_password=get_password_hash("supervisor123"),
                        full_name="ACP Pradeep Kumar",
                        badge_number="KAR-POL-3419",
                        role="Senior Investigator"
                    ),
                    User(
                        username="admin",
                        email="admin@police.kar.gov.in",
                        hashed_password=get_password_hash("admin123"),
                        full_name="Director Forensic AI",
                        badge_number="KAR-POL-0001",
                        role="Administrator"
                    )
                ]
                db.add_all(demo_users)
                db.commit()
        elif is_production and db.query(User).count() == 0:
            init_admin_user = os.getenv("INITIAL_ADMIN_USERNAME")
            init_admin_pass = os.getenv("INITIAL_ADMIN_PASSWORD")
            if init_admin_user and init_admin_pass:
                admin_obj = User(
                    username=init_admin_user,
                    email=os.getenv("INITIAL_ADMIN_EMAIL", f"{init_admin_user}@police.kar.gov.in"),
                    hashed_password=get_password_hash(init_admin_pass),
                    full_name="System Administrator",
                    badge_number="SYS-ADMIN-01",
                    role="Administrator"
                )
                db.add(admin_obj)
                db.commit()
                print(f"[SECURITY] Provisioned initial production administrator '{init_admin_user}'.")
            else:
                print("[SECURITY NOTICE] Production environment detected: Default demo accounts disabled. Provision authorized accounts via scripts/create_admin.py or INITIAL_ADMIN_* environment variables.")

        # 3. Seed Master Case
        if db.query(Case).count() == 0:
            master_case = Case(
                case_title="Operation Chakra: Inter-State Cyber & Narcotics Syndicate",
                case_number="CASE-BLR-2026-088",
                description="Cross-district investigation combining VoIP SIM-box extortion, synthetic narcotics shipments, and hawala layering.",
                status="Under Investigation",
                assigned_officer_id=1
            )
            db.add(master_case)
            db.commit()
            db.refresh(master_case)

            # 4. Seed 12 Synthetic FIRs
            for item in SYNTHETIC_FIRS:
                import datetime
                dt = datetime.datetime.strptime(item["CrimeRegisteredDate"], "%Y-%m-%d").date()
                fir = CaseMaster(
                    case_id=master_case.id,
                    CrimeNo=item["CrimeNo"],
                    CaseNo=item["CaseNo"],
                    CrimeRegisteredDate=dt,
                    PoliceStationName=item["PoliceStationName"],
                    DistrictName=item["DistrictName"],
                    StateName=item["StateName"],
                    CaseCategory=item["CaseCategory"],
                    GravityOffence=item["GravityOffence"],
                    CrimeMajorHead=item["CrimeMajorHead"],
                    CrimeMinorHead=item["CrimeMinorHead"],
                    CourtName=item["CourtName"],
                    IO_Name=item["IO_Name"],
                    IO_KGID=item["IO_KGID"],
                    latitude=item["latitude"],
                    longitude=item["longitude"],
                    BriefFacts=item["BriefFacts"]
                )
                db.add(fir)
                db.flush()

                # Complainant
                if item.get("complainant_name"):
                    c = ComplainantDetails(CaseMasterID=fir.CaseMasterID, ComplainantName=item["complainant_name"])
                    db.add(c)
                # Accused
                for acc_data in item.get("accused_list", []):
                    a = Accused(
                        CaseMasterID=fir.CaseMasterID,
                        AccusedName=acc_data["name"],
                        Alias=acc_data.get("alias"),
                        PersonID=acc_data.get("person_id", "A1"),
                        Phone=acc_data.get("phone")
                    )
                    db.add(a)
                db.commit()

        # 5. Idempotently project all 4 intelligence sources into the Knowledge Graph & DB:
        #    (1) Karnataka Police FIR Records
        #    (2) Telecom Call Detail Records (CDR)
        #    (3) Bank Transaction Ledgers & KYC Account Holders
        #    (4) Field / CCTV / ANPR Surveillance Reports
        existing_firs = db.query(CaseMaster).all()
        for fir in existing_firs:
            FIRService.sync_fir_to_graph(fir, db=db)

        # (2) Seed CDR calls & tower-zone geolocation links
        tower_links_seen = set()
        for rec in CDR_RECORDS:
            caller = rec["caller_number"]
            receiver = rec["receiver_number"]
            tower = rec["cell_tower_id"]
            knowledge_graph.add_entity(caller, "PhoneNumber", caller, metadata={"data_source": "CDR", "source_record": "CDR_SYNDICATE_2026.csv"}, db=db)
            knowledge_graph.add_entity(receiver, "PhoneNumber", receiver, metadata={"data_source": "CDR", "source_record": "CDR_SYNDICATE_2026.csv"}, db=db)
            knowledge_graph.add_relationship(
                caller, receiver, "CALLED",
                source_record="CDR_SYNDICATE_2026.csv",
                confidence=0.98,
                metadata={
                    "timestamp": rec["timestamp"],
                    "duration_sec": rec["duration_sec"],
                    "cell_tower_id": tower,
                    "data_source": "CDR"
                },
                db=db
            )
            # Connect caller's phone to its cell tower operational zone (once per phone-zone pair)
            zone_name = CELL_TOWER_LOCATIONS.get(tower)
            if zone_name and (caller, zone_name) not in tower_links_seen:
                tower_links_seen.add((caller, zone_name))
                loc_id = f"LOC-{zone_name.replace(' ', '_').upper()}"
                knowledge_graph.add_entity(
                    loc_id, "Location", zone_name,
                    metadata={"cell_tower_id": tower, "data_source": "CDR"},
                    db=db
                )
                knowledge_graph.add_relationship(
                    caller, loc_id, "PINGED_ZONE",
                    source_record="CDR_SYNDICATE_2026.csv",
                    confidence=0.94,
                    metadata={"cell_tower_id": tower, "data_source": "CDR"},
                    db=db
                )

        # (3) Seed Bank Transactions & KYC Account Holder links
        for acc_num, kyc in BANK_ACCOUNT_HOLDERS.items():
            holder_name = kyc["holder_name"]
            person_id = f"PERSON-{holder_name.replace(' ', '_').upper()}"
            knowledge_graph.add_entity(
                person_id, "Person", holder_name,
                metadata={"data_source": "BANK", "source_record": "BANK_TXN_LAYERED_2026.csv"},
                db=db
            )
            knowledge_graph.add_entity(
                acc_num, "BankAccount", f"A/C {acc_num[-4:]}",
                metadata={
                    "account_number": acc_num,
                    "holder_name": holder_name,
                    "bank": kyc["bank"],
                    "account_role": kyc["account_role"],
                    "data_source": "BANK",
                    "source_record": "BANK_TXN_LAYERED_2026.csv"
                },
                db=db
            )
            knowledge_graph.add_relationship(
                person_id, acc_num, "HOLDS_ACCOUNT",
                source_record="BANK_TXN_LAYERED_2026.csv",
                confidence=0.99,
                metadata={"bank": kyc["bank"], "account_role": kyc["account_role"], "data_source": "BANK"},
                db=db
            )

        for txn in BANK_RECORDS:
            from_acc = txn["from_account"]
            to_acc = txn["to_account"]
            knowledge_graph.add_entity(from_acc, "BankAccount", f"A/C {from_acc[-4:]}", metadata={"account_number": from_acc, "data_source": "BANK"}, db=db)
            knowledge_graph.add_entity(to_acc, "BankAccount", f"A/C {to_acc[-4:]}", metadata={"account_number": to_acc, "data_source": "BANK"}, db=db)
            knowledge_graph.add_relationship(
                from_acc, to_acc, "TRANSFERRED_TO",
                source_record="BANK_TXN_LAYERED_2026.csv",
                confidence=1.0,
                metadata={
                    "amount": txn["amount"],
                    "txn_type": txn["txn_type"],
                    "timestamp": txn["timestamp"],
                    "ref_no": txn["ref_no"],
                    "data_source": "BANK"
                },
                db=db
            )

        # (4) Seed Surveillance Reports (Field Tail, ANPR/CCTV, Branch CCTV, RF Intercepts)
        for surv in SURVEILLANCE_REPORTS:
            IngestionService.project_surveillance_record(
                surv,
                source_record="SURVEILLANCE_REPORTS_2026.csv",
                db=db
            )

        knowledge_graph.persist_all_to_db(db)

    finally:
        db.close()

@asynccontextmanager
async def lifespan(app: FastAPI):
    startup_event()
    yield

app = FastAPI(
    title=settings.PROJECT_NAME,
    version="2.5.0",
    description="Explainable Decision-Support Criminal Network Intelligence Platform conforming to Karnataka Police FIR Schema",
    lifespan=lifespan
)

# Enable CORS for Frontend with restricted origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
)

# Production Security Headers & Payload Size Limits Middleware
@app.middleware("http")
async def security_middleware(request: Request, call_next):
    # Enforce request payload size limits
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > (settings.MAX_UPLOAD_SIZE + 2 * 1024 * 1024):
        return JSONResponse(
            status_code=413,
            content={"detail": "Payload Too Large: Maximum allowed upload/request size exceeded."}
        )

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), camera=(), microphone=()"
    if getattr(settings, "ENVIRONMENT", "development") == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains; preload"
    return response

# Register API Sub-Routers
app.include_router(auth_routes.router, prefix=settings.API_V1_STR)
app.include_router(case_routes.router, prefix=settings.API_V1_STR)
app.include_router(ingestion_routes.router, prefix=settings.API_V1_STR)
app.include_router(entity_routes.router, prefix=settings.API_V1_STR)
app.include_router(graph_routes.router, prefix=settings.API_V1_STR)
app.include_router(analytics_routes.router, prefix=settings.API_V1_STR)
app.include_router(timeline_routes.router, prefix=settings.API_V1_STR)
app.include_router(query_routes.router, prefix=settings.API_V1_STR)
app.include_router(audit_routes.router, prefix=settings.API_V1_STR)
app.include_router(report_routes.router, prefix=settings.API_V1_STR)

# Mount Frontend Static Assets
frontend_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "frontend")
static_dir = os.path.join(frontend_dir, "static")

if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/api/health")
@app.get("/api/system/status")
@app.get("/health")
def health_check():
    now_iso = datetime.now(timezone.utc).isoformat()

    # 1. Evidence Database Health Check
    db_status = "CONNECTED"
    db_healthy = True
    db_details = "Secure Evidence Store Operational"
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        db_status = "DISCONNECTED"
        db_healthy = False
        db_details = "Evidence Store Unavailable"

    # 2. Intelligence Core Health Check
    intel_status = "ONLINE"
    intel_healthy = True
    intel_details = "Graph Analytics Engine Operational"
    try:
        _ = knowledge_graph.graph.number_of_nodes() if hasattr(knowledge_graph, 'graph') else 0
    except Exception:
        intel_status = "OFFLINE"
        intel_healthy = False
        intel_details = "Graph Analytics Engine Offline"

    # 3. Security Monitor Health Check
    sec_status = "ACTIVE"
    sec_healthy = True
    sec_details = "Sec 65B Audit & RBAC Active"
    try:
        if not settings.SECRET_KEY or len(settings.SECRET_KEY) < 16:
            sec_status = "DEGRADED"
            sec_healthy = False
            sec_details = "Security Configuration Alert"
        else:
            with engine.connect() as conn:
                _ = conn.execute(text("SELECT 1 FROM audit_logs LIMIT 1"))
    except Exception:
        sec_status = "DEGRADED"
        sec_healthy = False
        sec_details = "Audit Subsystem Alert"

    overall_healthy = db_healthy and intel_healthy and sec_healthy
    overall_status = "HEALTHY" if overall_healthy else ("DEGRADED" if (db_healthy or intel_healthy) else "UNHEALTHY")

    return {
        "status": overall_status,
        "platform": "TRINETRA Forensic Intelligence",
        "version": "2.5.0",
        "timestamp": now_iso,
        "services": {
            "intelligence_core": {
                "name": "Intelligence Core",
                "status": intel_status,
                "healthy": intel_healthy,
                "details": intel_details
            },
            "evidence_database": {
                "name": "Evidence Database",
                "status": db_status,
                "healthy": db_healthy,
                "details": db_details
            },
            "security_monitor": {
                "name": "Security Monitor",
                "status": sec_status,
                "healthy": sec_healthy,
                "details": sec_details
            }
        }
    }

@app.get("/api/system/diagnostics")
def system_diagnostics(
    current_user: User = Depends(require_role(["Admin", "Administrator", "Senior Investigator"]))
):
    """Authenticated endpoint for authorized Investigators to view granular operational metrics."""
    node_count = knowledge_graph.graph.number_of_nodes() if hasattr(knowledge_graph, 'graph') else 0
    edge_count = knowledge_graph.graph.number_of_edges() if hasattr(knowledge_graph, 'graph') else 0
    with engine.connect() as conn:
        audit_count = conn.execute(text("SELECT count(*) FROM audit_logs")).scalar()
        case_count = conn.execute(text("SELECT count(*) FROM cases")).scalar()
        evidence_count = conn.execute(text("SELECT count(*) FROM evidence_files")).scalar()

    return {
        "nodes": node_count,
        "edges": edge_count,
        "audit_logs": audit_count,
        "cases": case_count,
        "evidence_files": evidence_count,
        "database_backend": "PostgreSQL" if "postgres" in settings.DATABASE_URL else "SQLite",
        "storage_backend": settings.STORAGE_BACKEND,
        "environment": settings.ENVIRONMENT
    }

@app.get("/")
def serve_dashboard():
    index_file = os.path.join(frontend_dir, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return {"message": "TRINETRA Intelligence Platform API is active."}
