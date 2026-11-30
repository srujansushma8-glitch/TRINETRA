import pytest
import sys
import random
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient
from app.main import app, startup_event

@pytest.fixture(scope="module")
def client():
    startup_event()
    return TestClient(app)

@pytest.fixture(scope="module")
def investigator_auth(client):
    r = client.post("/api/auth/login", data={"username": "investigator", "password": "investigator123"})
    assert r.status_code == 200
    token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture(scope="module")
def supervisor_auth(client):
    r = client.post("/api/auth/login", data={"username": "supervisor", "password": "supervisor123"})
    assert r.status_code == 200
    token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture(scope="module")
def admin_auth(client):
    r = client.post("/api/auth/login", data={"username": "admin", "password": "admin123"})
    assert r.status_code == 200
    token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

# 1. AUTH ROUTER ENDPOINTS
def test_auth_endpoints(client, investigator_auth):
    # GET /api/auth/me
    r = client.get("/api/auth/me", headers=investigator_auth)
    assert r.status_code == 200
    user = r.json()
    assert user["username"] == "investigator"
    assert user["role"] == "Investigator"

    # POST /api/auth/register - test auto-demotion from Admin to Investigator
    rand_id = random.randint(10000, 99999)
    reg_payload = {
        "username": f"cadet_{rand_id}",
        "full_name": "Test Cadet Officer",
        "email": f"cadet_{rand_id}@police.karnataka.gov.in",
        "password": "SecurePassword123!",
        "badge_number": f"KAR-POL-{rand_id}",
        "role": "Administrator"  # Attempt privilege escalation
    }
    r = client.post("/api/auth/register", json=reg_payload)
    assert r.status_code == 200
    data = r.json()
    assert data["role"] == "Investigator", "Public registration must force role to Investigator"

    # POST /api/auth/login with wrong password
    r_bad = client.post("/api/auth/login", data={"username": "investigator", "password": "wrongpassword"})
    assert r_bad.status_code == 401

# 2. CASES ROUTER ENDPOINTS
def test_cases_endpoints(client, investigator_auth, supervisor_auth):
    # GET /api/cases
    r = client.get("/api/cases", headers=investigator_auth)
    assert r.status_code == 200
    cases = r.json()
    assert len(cases) > 0
    case_id = cases[0]["id"]

    # GET /api/cases/{case_id}
    r = client.get(f"/api/cases/{case_id}", headers=investigator_auth)
    assert r.status_code == 200
    assert r.json()["id"] == case_id

    # GET /api/cases/firs
    r = client.get("/api/cases/firs", headers=investigator_auth)
    assert r.status_code == 200
    firs = r.json()
    assert len(firs) > 0

    # GET /api/cases/cross-linkages
    r = client.get("/api/cases/cross-linkages", headers=supervisor_auth)
    assert r.status_code == 200
    cross = r.json()
    assert isinstance(cross, list)

    # POST /api/cases/firs - create new FIR
    rand_no = random.randint(10000, 99999)
    fir_payload = {
        "case_id": case_id,
        "CrimeNo": f"1044300062026{rand_no}",
        "CaseNo": f"2026{rand_no}",
        "CrimeRegisteredDate": "2026-04-18",
        "PoliceStationName": "Sadashivanagar Police Station",
        "DistrictName": "Bengaluru City",
        "CrimeMajorHead": "Financial Fraud & Cyber Extortion",
        "IO_Name": "Inspector Harish K",
        "complainant_name": "Arun Kumar",
        "accused_names": ["Vikram Malhotra", "Tariq Ali"],
        "BriefFacts": "Layered money mule operations detected across shell entities."
    }
    r = client.post("/api/cases/firs", headers=investigator_auth, json=fir_payload)
    assert r.status_code == 200
    res_fir = r.json()
    assert res_fir["CrimeNo"] == f"1044300062026{rand_no}"

# 3. EVIDENCE INGESTION ENDPOINTS
def test_ingestion_endpoints(client, investigator_auth):
    # POST /api/ingestion/upload CDR
    cdr_path = DATA_DIR / "cdr" / "CDR_SYNDICATE_2026.csv"
    with open(cdr_path, "rb") as f:
        r = client.post(
            "/api/ingestion/upload",
            headers=investigator_auth,
            data={"case_id": 1, "file_type": "CDR_CSV"},
            files={"file": ("CDR_SYNDICATE_2026.csv", f, "text/csv")}
        )
    assert r.status_code == 200
    assert r.json()["status"] == "PROCESSED"

    # GET /api/ingestion/files/1
    r = client.get("/api/ingestion/files/1", headers=investigator_auth)
    assert r.status_code == 200
    files = r.json()
    assert len(files) > 0
    assert any(f.get("file_hash") is not None for f in files)

# 4. GRAPH ROUTER ENDPOINTS
def test_graph_endpoints(client, investigator_auth):
    # GET /api/graph/subgraph
    r = client.get("/api/graph/subgraph?depth=2", headers=investigator_auth)
    assert r.status_code == 200
    data = r.json()
    assert "elements" in data
    assert "total_nodes" in data
    assert "total_edges" in data

    # GET /api/graph/stats
    r = client.get("/api/graph/stats", headers=investigator_auth)
    assert r.status_code == 200
    stats = r.json()
    assert "total_nodes" in stats
    assert "total_edges" in stats
    assert "node_breakdown" in stats

    # GET /api/graph/path
    r = client.get("/api/graph/path?source=PERSON-VIKRAM_MALHOTRA&target=9886012345", headers=investigator_auth)
    assert r.status_code == 200
    path_data = r.json()
    assert path_data["found"] is True
    assert "disclaimer" in path_data

# 5. ANALYTICS ROUTER ENDPOINTS
def test_analytics_endpoints(client, investigator_auth):
    # GET /api/analytics/influencers
    r = client.get("/api/analytics/influencers", headers=investigator_auth)
    assert r.status_code == 200
    infs = r.json()
    assert len(infs) > 0
    assert "composite_score" in infs[0]
    assert "betweenness" in infs[0]

    # GET /api/analytics/communities
    r = client.get("/api/analytics/communities", headers=investigator_auth)
    assert r.status_code == 200
    comms = r.json()
    assert isinstance(comms, list)
    assert len(comms) > 0
    assert "community_id" in comms[0]

    # GET /api/analytics/anomalies
    r = client.get("/api/analytics/anomalies", headers=investigator_auth)
    assert r.status_code == 200
    anoms = r.json()
    assert len(anoms) > 0
    assert "disclaimer" in anoms[0]

    # GET /api/analytics/predicted-links
    r = client.get("/api/analytics/predicted-links", headers=investigator_auth)
    assert r.status_code == 200
    plinks = r.json()
    assert isinstance(plinks, list)

# 6. ENTITY RESOLUTION ENDPOINTS
def test_entity_resolution_endpoints(client, supervisor_auth):
    # POST /api/entities/discover-candidates
    r = client.post("/api/entities/discover-candidates", headers=supervisor_auth)
    assert r.status_code == 200
    
    # GET /api/entities/candidates
    r = client.get("/api/entities/candidates", headers=supervisor_auth)
    assert r.status_code == 200
    cands = r.json()
    assert len(cands) > 0
    
    # POST /api/entities/merge/{id}?action=APPROVE
    cand_id = cands[0]["id"]
    r_app = client.post(f"/api/entities/merge/{cand_id}?action=APPROVE", headers=supervisor_auth)
    assert r_app.status_code == 200
    assert r_app.json()["status"] == "APPROVED"

# 7. TIMELINE ROUTER ENDPOINTS
def test_timeline_endpoints(client, investigator_auth):
    # GET /api/timeline
    r = client.get("/api/timeline", headers=investigator_auth)
    assert r.status_code == 200
    timeline = r.json()
    assert len(timeline) > 0
    assert "is_correlated" in timeline[0]

# 8. QUERY ROUTER ENDPOINTS
def test_query_endpoints(client, investigator_auth):
    # POST /api/query
    q_payload = {"query_text": "Who called 9886012345?"}
    r = client.post("/api/query", headers=investigator_auth, json=q_payload)
    assert r.status_code == 200
    res = r.json()
    assert res["matched_intent"] == "CDR_COMMUNICATION_LOOKUP"
    assert "results" in res

# 9. AUDIT ROUTER ENDPOINTS
def test_audit_endpoints(client, supervisor_auth, admin_auth):
    # GET /api/audit
    r = client.get("/api/audit", headers=supervisor_auth)
    assert r.status_code == 200
    logs = r.json()
    assert len(logs) > 0
    assert "current_hash" in logs[0]
    assert "prev_hash" in logs[0]

    # GET /api/audit/verify
    r = client.get("/api/audit/verify", headers=admin_auth)
    assert r.status_code == 200
    v_data = r.json()
    assert v_data["status"] == "VALID"
    assert v_data["chain_length"] > 0

# 10. REPORT ROUTER ENDPOINTS
def test_report_endpoints(client, investigator_auth):
    # GET /api/reports/generate/1
    r = client.get("/api/reports/generate/1", headers=investigator_auth)
    assert r.status_code == 200
    assert r.headers.get("content-type") == "application/pdf"
    assert len(r.content) > 1000
