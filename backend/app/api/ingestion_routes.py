import hashlib
import json
import csv
import uuid
import re
import datetime
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.config import settings
from app.database import get_db
from app.models import EvidenceFile, User, Case, CDRRecord, BankTransaction
from app.schemas import EvidenceFileResponse, CDRRecordResponse, BankTransactionResponse
from app.auth.security import get_current_user
from app.services.ingestion_service import IngestionService
from app.services.nlp_service import NLPService
from app.services.graph_service import knowledge_graph
from app.services.lead_service import LeadService
from app.services.audit_service import AuditService

router = APIRouter(prefix="/ingestion", tags=["Multi-Source Ingestion & OCR"])

def sanitize_filename(filename: str) -> str:
    """Sanitize uploaded filename to prevent directory traversal and injection attacks."""
    raw = Path(filename or "evidence").name
    # Strip null bytes and control characters
    cleaned = re.sub(r'[\x00-\x1f\x7f]', '', raw)
    # Strip dangerous filesystem symbols
    cleaned = re.sub(r'[\\/:*?"<>|]', '_', cleaned)
    # Remove leading dots to prevent hidden file attacks
    cleaned = cleaned.lstrip('.')
    return cleaned or "evidence"

@router.post("/upload")
async def upload_evidence(
    case_id: int = Form(...),
    file_type: str = Form(...),  # FIR_PDF, CDR_CSV, BANK_CSV, SCAN_OCR
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    allowed_types = {
        "FIR_PDF": ".pdf",
        "SCAN_OCR": ".pdf",
        "CDR_CSV": ".csv",
        "BANK_CSV": ".csv",
        "SURVEILLANCE_CSV": ".csv",
    }
    if file_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Unsupported evidence type.")

    original_name = sanitize_filename(file.filename or "evidence")
    extension = Path(original_name).suffix.lower()
    if extension != allowed_types[file_type]:
        raise HTTPException(status_code=400, detail=f"{file_type} requires a {allowed_types[file_type]} file.")

    case = db.query(Case).filter(Case.id == case_id).first()
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found.")
    if current_user.role not in ["Supervisor", "Admin"] and case.assigned_officer_id != current_user.id:
        raise HTTPException(status_code=403, detail="You are not assigned to this case.")

    # Read with a hard size limit before writing anything to disk.
    content = await file.read(settings.MAX_UPLOAD_SIZE + 1)
    if not content:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")
    if len(content) > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(status_code=413, detail="File exceeds the 10 MB upload limit.")
    if file_type in {"FIR_PDF", "SCAN_OCR"} and not content.startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="The uploaded file is not a valid PDF.")
    if file_type in {"CDR_CSV", "BANK_CSV", "SURVEILLANCE_CSV"}:
        try:
            decoded_csv = content.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise HTTPException(status_code=400, detail="CSV must use UTF-8 encoding.")
        reader = csv.reader(decoded_csv.splitlines())
        headers = {header.strip() for header in next(reader, [])}
        if file_type == "CDR_CSV":
            required = {"caller_number", "receiver_number", "timestamp", "duration_sec"}
        elif file_type == "BANK_CSV":
            required = {"from_account", "to_account", "amount", "timestamp"}
        else:
            required = {"report_id", "timestamp", "location", "subjects_observed", "summary"}
        missing = sorted(required - headers)
        if missing:
            raise HTTPException(status_code=422, detail=f"CSV is missing required columns: {', '.join(missing)}")

    case_upload_dir = Path(settings.UPLOAD_DIR) / f"case_{case_id}"
    case_upload_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}{extension}"
    save_path = case_upload_dir / stored_name
    save_path.write_bytes(content)
    file_size = len(content)
    file_checksum = hashlib.sha256(content).hexdigest()
    entities_count = 0
    extracted_summary = {}

    try:
        # Initial placeholder evidence file to establish DB ID
        ev_file = EvidenceFile(
            case_id=case_id,
            uploaded_by_id=current_user.id,
            file_name=original_name,
            file_type=file_type,
            file_path=str(save_path),
            file_size=file_size,
            extracted_entities_count=0,
            status="PROCESSING",
            file_hash=file_checksum
        )
        db.add(ev_file)
        db.flush()

        if file_type in {"FIR_PDF", "SCAN_OCR"}:
            parsed = IngestionService.parse_pdf(str(save_path))
            ents = parsed.get("entities", {})
            entities_count = sum(len(v) for v in ents.values() if isinstance(v, list))
            extracted_summary = ents
            
            # Project extracted entities into persistent knowledge graph
            for p in ents.get("persons", []):
                p_id = f"PERSON-{p['value'].replace(' ', '_').upper()}"
                knowledge_graph.add_entity(p_id, "Person", p["value"], metadata={"source": original_name, "sha256": file_checksum}, db=db)
            for ph in ents.get("phones", []):
                knowledge_graph.add_entity(ph["value"], "PhoneNumber", ph["value"], metadata={"source": original_name, "sha256": file_checksum}, db=db)
            for acc in ents.get("bank_accounts", []):
                knowledge_graph.add_entity(acc["value"], "BankAccount", f"A/C {acc['value'][-4:]}", metadata={"source": original_name, "sha256": file_checksum}, db=db)
            for v in ents.get("vehicles", []):
                knowledge_graph.add_entity(v["value"], "Vehicle", v["value"], metadata={"source": original_name, "sha256": file_checksum}, db=db)
            for item_id in ents.get("ids", []):
                knowledge_graph.add_entity(f"ID-{item_id['value']}", item_id.get("type", "GovernmentID"), item_id["value"], metadata={"source": original_name, "sha256": file_checksum}, db=db)
            
        elif file_type == "CDR_CSV":
            parsed = IngestionService.parse_cdr_csv(str(save_path))
            entities_count = len(parsed.get("unique_phones", []))
            for rec in parsed.get("records", []):
                caller = rec["caller"]
                receiver = rec["receiver"]
                knowledge_graph.add_entity(caller, "PhoneNumber", caller, db=db)
                knowledge_graph.add_entity(receiver, "PhoneNumber", receiver, db=db)
                knowledge_graph.add_relationship(
                    caller, receiver, "CALLED",
                    source_record=original_name,
                    confidence=0.98,
                    metadata={
                        "timestamp": rec["timestamp"],
                        "duration_sec": rec["duration_sec"],
                        "cell_tower_id": rec["cell_tower_id"],
                        "evidence_sha256": file_checksum,
                    },
                    db=db
                )
                
                # Persist to relational CDR table
                ts = None
                try:
                    ts = datetime.datetime.fromisoformat(rec["timestamp"].replace(" ", "T"))
                except Exception:
                    ts = datetime.datetime.utcnow()
                
                cdr_entry = CDRRecord(
                    case_id=case_id,
                    evidence_id=ev_file.id,
                    caller_number=caller,
                    receiver_number=receiver,
                    call_timestamp=ts,
                    duration_sec=rec.get("duration_sec", 0),
                    cell_tower_id=rec.get("cell_tower_id"),
                    location_metadata=rec.get("cell_tower_id")
                )
                db.add(cdr_entry)

            extracted_summary = {
                "phones_ingested": entities_count,
                "calls_linked": len(parsed.get("records", [])),
                "validation_errors": parsed.get("validation_errors", [])
            }
            
        elif file_type == "BANK_CSV":
            parsed = IngestionService.parse_bank_csv(str(save_path))
            entities_count = len(parsed.get("unique_accounts", []))
            holders_linked = 0
            for txn in parsed.get("transactions", []):
                from_acc = txn["from_account"]
                to_acc = txn["to_account"]
                knowledge_graph.add_entity(from_acc, "BankAccount", f"A/C {from_acc[-4:]}", metadata={"account_number": from_acc, "data_source": "BANK", "source_record": original_name}, db=db)
                knowledge_graph.add_entity(to_acc, "BankAccount", f"A/C {to_acc[-4:]}", metadata={"account_number": to_acc, "data_source": "BANK", "source_record": original_name}, db=db)
                if txn.get("from_holder"):
                    p_from = f"PERSON-{txn['from_holder'].replace(' ', '_').upper()}"
                    knowledge_graph.add_entity(p_from, "Person", txn["from_holder"], metadata={"data_source": "BANK", "source_record": original_name}, db=db)
                    knowledge_graph.add_relationship(
                        p_from, from_acc, "HOLDS_ACCOUNT",
                        source_record=original_name,
                        confidence=0.98,
                        metadata={"data_source": "BANK", "evidence_sha256": file_checksum},
                        db=db
                    )
                    holders_linked += 1
                if txn.get("to_holder"):
                    p_to = f"PERSON-{txn['to_holder'].replace(' ', '_').upper()}"
                    knowledge_graph.add_entity(p_to, "Person", txn["to_holder"], metadata={"data_source": "BANK", "source_record": original_name}, db=db)
                    knowledge_graph.add_relationship(
                        p_to, to_acc, "HOLDS_ACCOUNT",
                        source_record=original_name,
                        confidence=0.98,
                        metadata={"data_source": "BANK", "evidence_sha256": file_checksum},
                        db=db
                    )
                    holders_linked += 1
                knowledge_graph.add_relationship(
                    from_acc, to_acc, "TRANSFERRED_TO",
                    source_record=original_name,
                    confidence=1.0,
                    metadata={
                        "amount": txn["amount"],
                        "txn_type": txn["txn_type"],
                        "timestamp": txn["timestamp"],
                        "ref_no": txn["ref_no"],
                        "data_source": "BANK",
                        "evidence_sha256": file_checksum,
                    },
                    db=db
                )

                # Persist to relational BankTransaction table
                ts = None
                try:
                    ts = datetime.datetime.fromisoformat(txn["timestamp"].replace(" ", "T"))
                except Exception:
                    ts = datetime.datetime.utcnow()

                bank_entry = BankTransaction(
                    case_id=case_id,
                    evidence_id=ev_file.id,
                    from_account=from_acc,
                    to_account=to_acc,
                    amount=txn.get("amount", 0.0),
                    txn_timestamp=ts,
                    ref_no=txn.get("ref_no"),
                    txn_type=txn.get("txn_type", "TRANSFER"),
                    description=txn.get("remarks") or f"Transfer from {from_acc[-4:]} to {to_acc[-4:]}"
                )
                db.add(bank_entry)

            extracted_summary = {
                "accounts_ingested": entities_count,
                "transfers_linked": len(parsed.get("transactions", [])),
                "holders_linked": holders_linked,
                "validation_errors": parsed.get("validation_errors", [])
            }

        elif file_type == "SURVEILLANCE_CSV":
            parsed = IngestionService.parse_surveillance_csv(str(save_path))
            for rec in parsed.get("reports", []):
                IngestionService.project_surveillance_record(
                    rec,
                    source_record=original_name,
                    file_checksum=file_checksum,
                    db=db
                )
            entities_count = (
                len(parsed.get("unique_subjects", []))
                + len(parsed.get("unique_phones", []))
                + len(parsed.get("unique_accounts", []))
                + len(parsed.get("unique_vehicles", []))
            )
            extracted_summary = {
                "reports_ingested": parsed.get("total_reports", 0),
                "subjects_sighted": len(parsed.get("unique_subjects", [])),
                "phones_intercepted": len(parsed.get("unique_phones", [])),
                "accounts_observed": len(parsed.get("unique_accounts", [])),
                "vehicles_sighted": len(parsed.get("unique_vehicles", [])),
                "validation_errors": parsed.get("validation_errors", [])
            }
    
        # Finalize evidence record in database
        ev_file.extracted_entities_count = entities_count
        ev_file.status = "PROCESSED"
        ev_file.extraction_summary_json = json.dumps(extracted_summary)
        db.commit()
        db.refresh(ev_file)

        # Automatically discover and update investigative leads for the case
        try:
            LeadService.generate_leads_for_case(case_id, db)
        except Exception:
            pass
        
        AuditService.log_action(
            db=db,
            actor_username=current_user.username,
            action="INGEST_EVIDENCE",
            resource=f"EvidenceFile:{original_name}",
            case_id=case_id,
            user_id=current_user.id,
            details=f"Ingested {file_type} with {entities_count} entities extracted. SHA-256: {file_checksum}"
        )
        
        return {
            "file_id": ev_file.id,
            "file_name": ev_file.file_name,
            "file_type": ev_file.file_type,
            "file_hash": file_checksum,
            "entities_extracted_count": entities_count,
            "summary": extracted_summary,
            "status": "PROCESSED"
        }
    except HTTPException:
        db.rollback()
        save_path.unlink(missing_ok=True)
        raise
    except Exception as e:
        db.rollback()
        save_path.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail=f"Evidence processing failed: {str(e)}")

@router.get("/files", response_model=List[EvidenceFileResponse])
def get_all_evidence_files(
    case_id: Optional[int] = Query(None, description="Optional case ID filter"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List accessible evidence files across cases."""
    query = db.query(EvidenceFile)
    if case_id is not None:
        case = db.query(Case).filter(Case.id == case_id).first()
        if not case:
            raise HTTPException(status_code=404, detail="Case not found.")
        if current_user.role not in ["Supervisor", "Admin"] and case.assigned_officer_id != current_user.id:
            raise HTTPException(status_code=403, detail="You are not assigned to this case.")
        query = query.filter(EvidenceFile.case_id == case_id)
    elif current_user.role not in ["Supervisor", "Admin"]:
        assigned_case_ids = [c.id for c in db.query(Case.id).filter(Case.assigned_officer_id == current_user.id).all()]
        query = query.filter(EvidenceFile.case_id.in_(assigned_case_ids))

    return query.order_by(EvidenceFile.uploaded_at.desc()).all()

@router.get("/files/{case_id}", response_model=List[EvidenceFileResponse])
def get_case_evidence_files(case_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    case = db.query(Case).filter(Case.id == case_id).first()
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found.")
    if current_user.role not in ["Supervisor", "Admin"] and case.assigned_officer_id != current_user.id:
        raise HTTPException(status_code=403, detail="You are not assigned to this case.")
    return db.query(EvidenceFile).filter(EvidenceFile.case_id == case_id).order_by(EvidenceFile.uploaded_at.desc()).all()

@router.get("/download/{file_id}")
def download_evidence_file(
    file_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Securely download authorized evidence file."""
    ev = db.query(EvidenceFile).filter(EvidenceFile.id == file_id).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Evidence record not found.")

    case = db.query(Case).filter(Case.id == ev.case_id).first()
    if current_user.role not in ["Supervisor", "Admin"] and (not case or case.assigned_officer_id != current_user.id):
        raise HTTPException(status_code=403, detail="You are not authorized to download evidence for this case.")

    file_path = Path(ev.file_path)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Physical evidence file not found on server storage.")

    AuditService.log_action(
        db=db,
        actor_username=current_user.username,
        action="DOWNLOAD_EVIDENCE",
        resource=f"EvidenceFile:{ev.file_name}",
        case_id=ev.case_id,
        user_id=current_user.id,
        details=f"Downloaded file '{ev.file_name}'. SHA-256: {ev.file_hash}"
    )

    media_type = "application/pdf" if ev.file_type in {"FIR_PDF", "SCAN_OCR"} else "text/csv"
    return FileResponse(
        str(file_path),
        media_type=media_type,
        filename=ev.file_name
    )

@router.get("/verify/{file_id}")
def verify_evidence_integrity(
    file_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Recalculate physical file SHA-256 and verify against database recorded hash."""
    ev = db.query(EvidenceFile).filter(EvidenceFile.id == file_id).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Evidence record not found.")

    file_path = Path(ev.file_path)
    if not file_path.exists():
        return {
            "file_id": ev.id,
            "file_name": ev.file_name,
            "status": "FILE_MISSING",
            "recorded_hash": ev.file_hash,
            "calculated_hash": None,
            "integrity_valid": False
        }

    content = file_path.read_bytes()
    recalculated = hashlib.sha256(content).hexdigest()
    is_valid = (recalculated == ev.file_hash)

    AuditService.log_action(
        db=db,
        actor_username=current_user.username,
        action="VERIFY_EVIDENCE_HASH",
        resource=f"EvidenceFile:{ev.file_name}",
        case_id=ev.case_id,
        user_id=current_user.id,
        details=f"Integrity check result: {'VALID' if is_valid else 'TAMPERED'} for {ev.file_name}"
    )

    return {
        "file_id": ev.id,
        "file_name": ev.file_name,
        "recorded_hash": ev.file_hash,
        "calculated_hash": recalculated,
        "integrity_valid": is_valid,
        "file_size_bytes": len(content),
        "status": "VALID" if is_valid else "TAMPERED"
    }

@router.get("/financial-summary")
def get_financial_summary(
    case_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Summarize financial ledger transactions, total volume, distinct accounts, and multi-hop flows."""
    query = db.query(BankTransaction)
    if case_id is not None:
        query = query.filter(BankTransaction.case_id == case_id)
    txns = query.all()

    total_records = len(txns)
    total_volume = sum(t.amount for t in txns) if txns else 0.0
    senders = {t.from_account for t in txns if t.from_account}
    receivers = {t.to_account for t in txns if t.to_account}

    # Find pass-through / multi-hop accounts
    inflows = set(receivers)
    outflows = set(senders)
    multihop_accounts = list(inflows & outflows)

    # Calculate top flows
    flow_map = {}
    for t in txns:
        key = (t.from_account, t.to_account)
        if key not in flow_map:
            flow_map[key] = {"total_amount": 0.0, "count": 0}
        flow_map[key]["total_amount"] += t.amount
        flow_map[key]["count"] += 1

    top_flows = [
        {
            "from_account": k[0],
            "to_account": k[1],
            "total_amount": v["total_amount"],
            "formatted_amount": f"₹{v['total_amount']:,.2f}",
            "txn_count": v["count"]
        }
        for k, v in sorted(flow_map.items(), key=lambda item: item[1]["total_amount"], reverse=True)[:15]
    ]

    return {
        "total_records": total_records,
        "total_volume": round(total_volume, 2),
        "formatted_volume": f"₹{total_volume:,.2f}",
        "distinct_senders": len(senders),
        "distinct_receivers": len(receivers),
        "multihop_accounts_count": len(multihop_accounts),
        "multihop_accounts": multihop_accounts,
        "top_flows": top_flows
    }

@router.get("/transactions")
def get_bank_transactions_list(
    case_id: Optional[int] = Query(None),
    account: Optional[str] = Query(None),
    min_amount: Optional[float] = Query(None),
    max_amount: Optional[float] = Query(None),
    limit: int = Query(200, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve bank transactions with optional filters and associated case metadata."""
    query = db.query(BankTransaction)
    if case_id is not None:
        query = query.filter(BankTransaction.case_id == case_id)
    if account:
        query = query.filter((BankTransaction.from_account.contains(account)) | (BankTransaction.to_account.contains(account)))
    if min_amount is not None:
        query = query.filter(BankTransaction.amount >= min_amount)
    if max_amount is not None:
        query = query.filter(BankTransaction.amount <= max_amount)

    total_count = query.count()
    txns = query.order_by(BankTransaction.txn_timestamp.desc()).offset(offset).limit(limit).all()

    # Pre-fetch case numbers
    case_map = {c.id: c.case_number for c in db.query(Case.id, Case.case_number).all()}

    results = []
    for t in txns:
        results.append({
            "id": t.id,
            "case_id": t.case_id,
            "case_number": case_map.get(t.case_id, "N/A"),
            "from_account": t.from_account,
            "to_account": t.to_account,
            "amount": t.amount,
            "formatted_amount": f"₹{t.amount:,.2f}",
            "currency": t.currency or "INR",
            "txn_type": t.txn_type,
            "ref_no": t.ref_no,
            "txn_timestamp": t.txn_timestamp.isoformat() if t.txn_timestamp else None,
            "source_file": t.source_file
        })

    return {
        "total": total_count,
        "items": results
    }

@router.get("/cdr-summary")
def get_cdr_summary(
    case_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Summarize CDR records, distinct subscribers, cumulative talk time, and frequent communication channels."""
    query = db.query(CDRRecord)
    if case_id is not None:
        query = query.filter(CDRRecord.case_id == case_id)
    records = query.all()

    total_records = len(records)
    total_sec = sum(r.duration_sec for r in records if r.duration_sec) if records else 0
    hrs = total_sec // 3600
    mins = (total_sec % 3600) // 60
    secs = total_sec % 60
    formatted_duration = f"{hrs}h {mins}m {secs}s" if hrs > 0 else f"{mins}m {secs}s"

    callers = {r.caller_number for r in records if r.caller_number}
    receivers = {r.receiver_number for r in records if r.receiver_number}
    all_numbers = callers | receivers
    towers = {r.cell_tower_id for r in records if r.cell_tower_id}

    pair_map = {}
    for r in records:
        if not r.caller_number or not r.receiver_number:
            continue
        p = tuple(sorted([r.caller_number, r.receiver_number]))
        if p not in pair_map:
            pair_map[p] = {"count": 0, "duration": 0}
        pair_map[p]["count"] += 1
        pair_map[p]["duration"] += (r.duration_sec or 0)

    top_pairs = [
        {
            "party_a": k[0],
            "party_b": k[1],
            "call_count": v["count"],
            "total_duration_sec": v["duration"],
            "formatted_duration": f"{v['duration'] // 60}m {v['duration'] % 60}s"
        }
        for k, v in sorted(pair_map.items(), key=lambda item: item[1]["count"], reverse=True)[:15]
    ]

    return {
        "total_records": total_records,
        "total_duration_sec": total_sec,
        "formatted_duration": formatted_duration,
        "distinct_phone_numbers": len(all_numbers),
        "distinct_cell_towers": len(towers),
        "top_pairs": top_pairs
    }

@router.get("/cdr")
def get_cdr_records_list(
    case_id: Optional[int] = Query(None),
    number: Optional[str] = Query(None),
    tower: Optional[str] = Query(None),
    limit: int = Query(200, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve Call Detail Records with optional filtering by phone number or cell tower."""
    query = db.query(CDRRecord)
    if case_id is not None:
        query = query.filter(CDRRecord.case_id == case_id)
    if number:
        query = query.filter((CDRRecord.caller_number.contains(number)) | (CDRRecord.receiver_number.contains(number)))
    if tower:
        query = query.filter(CDRRecord.cell_tower_id.contains(tower))

    total_count = query.count()
    records = query.order_by(CDRRecord.call_timestamp.desc()).offset(offset).limit(limit).all()
    case_map = {c.id: c.case_number for c in db.query(Case.id, Case.case_number).all()}

    results = []
    for r in records:
        dur = r.duration_sec or 0
        results.append({
            "id": r.id,
            "case_id": r.case_id,
            "case_number": case_map.get(r.case_id, "N/A"),
            "caller_number": r.caller_number,
            "receiver_number": r.receiver_number,
            "call_timestamp": r.call_timestamp.isoformat() if r.call_timestamp else None,
            "duration_sec": dur,
            "formatted_duration": f"{dur // 60}m {dur % 60}s",
            "call_type": r.call_type or "Voice",
            "cell_tower_id": r.cell_tower_id,
            "source_file": r.source_file
        })

    return {
        "total": total_count,
        "items": results
    }

@router.get("/cdr/{case_id}", response_model=List[CDRRecordResponse])
def get_case_cdr_records(
    case_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve ingested Call Detail Records for a case."""
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found.")
    if current_user.role not in ["Supervisor", "Admin"] and case.assigned_officer_id != current_user.id:
        raise HTTPException(status_code=403, detail="You are not authorized to view CDR records for this case.")

    return db.query(CDRRecord).filter(CDRRecord.case_id == case_id).order_by(CDRRecord.call_timestamp.desc()).limit(200).all()

@router.get("/transactions/{case_id}", response_model=List[BankTransactionResponse])
def get_case_bank_transactions(
    case_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve ingested bank transactions for a case."""
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found.")
    if current_user.role not in ["Supervisor", "Admin"] and case.assigned_officer_id != current_user.id:
        raise HTTPException(status_code=403, detail="You are not authorized to view financial records for this case.")

    return db.query(BankTransaction).filter(BankTransaction.case_id == case_id).order_by(BankTransaction.txn_timestamp.desc()).limit(200).all()
