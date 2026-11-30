from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import (
    Case, CaseMaster, ComplainantDetails, Accused, Victim,
    ActSectionAssociation, User, CaseNote, EvidenceFile, InvestigativeLead
)
from app.schemas import (
    CaseCreate, CaseUpdate, CaseResponse, FIRCreate,
    CaseNoteCreate, CaseNoteResponse
)
from app.auth.security import get_current_user, require_role, require_mutation_allowed, normalize_role
from app.services.fir_service import FIRService
from app.services.audit_service import AuditService

router = APIRouter(prefix="/cases", tags=["Case & FIR Management"])

@router.get("", response_model=List[CaseResponse])
def get_all_cases(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Return cases accessible to the authenticated user.
    Supervisors, Admins, and Auditors can view all cases. Investigators only see cases assigned to them.
    """
    is_privileged = normalize_role(current_user.role) in ("Administrator", "Senior Investigator", "Read-only Auditor")
    if is_privileged:
        return db.query(Case).all()
    return db.query(Case).filter(Case.assigned_officer_id == current_user.id).all()

@router.post("", response_model=CaseResponse)
def create_case(case_in: CaseCreate, db: Session = Depends(get_db), current_user: User = Depends(require_mutation_allowed)):
    existing = db.query(Case).filter(Case.case_number == case_in.case_number).first()
    if existing:
        raise HTTPException(status_code=400, detail="Case number already exists")
        
    case = Case(
        case_title=case_in.case_title,
        case_number=case_in.case_number,
        description=case_in.description,
        status=case_in.status or "Under Investigation",
        priority=getattr(case_in, "priority", "High") or "High",
        assigned_officer_id=current_user.id
    )
    db.add(case)
    db.commit()
    db.refresh(case)
    
    AuditService.log_action(
        db=db,
        actor_username=current_user.username,
        action="CREATE_CASE",
        resource=f"Case:{case.case_number}",
        case_id=case.id,
        user_id=current_user.id,
        details=f"Created case '{case.case_title}' (Priority: {case.priority})"
    )
    return case

@router.get("/firs")
def get_all_firs(
    case_id: Optional[int] = Query(None, description="Optional case ID filter"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve FIRs with case-level scoping and authorization checks."""
    query = db.query(CaseMaster)
    
    if case_id is not None:
        case = db.query(Case).filter(Case.id == case_id).first()
        if not case:
            raise HTTPException(status_code=404, detail="Case not found")
        if current_user.role not in ["Supervisor", "Admin"] and case.assigned_officer_id != current_user.id:
            raise HTTPException(status_code=403, detail="You are not assigned to this case.")
        query = query.filter(CaseMaster.case_id == case_id)
    elif current_user.role not in ["Supervisor", "Admin"]:
        # If no specific case requested, investigator only sees FIRs belonging to their assigned cases
        assigned_case_ids = [c.id for c in db.query(Case.id).filter(Case.assigned_officer_id == current_user.id).all()]
        query = query.filter((CaseMaster.case_id.in_(assigned_case_ids)) | (CaseMaster.case_id == None))

    firs = query.all()
    results = []
    for f in firs:
        results.append({
            "CaseMasterID": f.CaseMasterID,
            "case_id": f.case_id,
            "CrimeNo": f.CrimeNo,
            "CaseNo": f.CaseNo,
            "CrimeRegisteredDate": str(f.CrimeRegisteredDate),
            "PoliceStationName": f.PoliceStationName,
            "DistrictName": f.DistrictName,
            "CaseCategory": f.CaseCategory,
            "GravityOffence": f.GravityOffence,
            "CrimeMajorHead": f.CrimeMajorHead,
            "BriefFacts": f.BriefFacts,
            "accused": [a.AccusedName for a in f.accused_list],
            "complainants": [c.ComplainantName for c in f.complainants]
        })
    return results

@router.post("/firs")
def create_fir(fir_in: FIRCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Register a new Karnataka Police FIR using atomic database transaction."""
    if not FIRService.validate_crime_no(fir_in.CrimeNo):
        raise HTTPException(
            status_code=400,
            detail="Invalid Karnataka Police Crime Number format. Must be 18 digits (e.g. 104430006202600001)."
        )
        
    existing = db.query(CaseMaster).filter(CaseMaster.CrimeNo == fir_in.CrimeNo).first()
    if existing:
        raise HTTPException(status_code=400, detail="FIR with this Crime Number already exists")

    if fir_in.case_id is not None:
        case = db.query(Case).filter(Case.id == fir_in.case_id).first()
        if not case:
            raise HTTPException(status_code=404, detail="Referenced Case not found")
        if current_user.role not in ["Supervisor", "Admin"] and case.assigned_officer_id != current_user.id:
            raise HTTPException(status_code=403, detail="You are not authorized to add FIR to this case.")

    # Atomic database transaction for FIR, Complainant, and Accused records
    try:
        fir = CaseMaster(
            case_id=fir_in.case_id,
            CrimeNo=fir_in.CrimeNo,
            CaseNo=fir_in.CaseNo or FIRService.extract_case_no_from_crime_no(fir_in.CrimeNo),
            CrimeRegisteredDate=fir_in.CrimeRegisteredDate,
            PoliceStationName=fir_in.PoliceStationName,
            DistrictName=fir_in.DistrictName,
            StateName=fir_in.StateName or "Karnataka",
            CaseCategory=fir_in.CaseCategory or "FIR",
            GravityOffence=fir_in.GravityOffence or "Heinous",
            CrimeMajorHead=fir_in.CrimeMajorHead,
            CrimeMinorHead=fir_in.CrimeMinorHead,
            CourtName=fir_in.CourtName,
            IO_Name=fir_in.IO_Name,
            IO_KGID=fir_in.IO_KGID,
            latitude=fir_in.latitude,
            longitude=fir_in.longitude,
            BriefFacts=fir_in.BriefFacts
        )
        db.add(fir)
        db.flush()  # Populate CaseMasterID for foreign key relations before commit
        
        # Complainant
        if fir_in.complainant_name:
            comp = ComplainantDetails(CaseMasterID=fir.CaseMasterID, ComplainantName=fir_in.complainant_name)
            db.add(comp)
            
        # Accused List
        for idx, name in enumerate(fir_in.accused_names or []):
            acc = Accused(
                CaseMasterID=fir.CaseMasterID,
                AccusedName=name,
                PersonID=f"A{idx+1}"
            )
            db.add(acc)
            
        db.commit()
        db.refresh(fir)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Database transaction failed during FIR creation: {str(e)}")
    
    # Sync to Knowledge Graph (with database persistence)
    FIRService.sync_fir_to_graph(fir, db=db)
    
    AuditService.log_action(
        db=db,
        actor_username=current_user.username,
        action="REGISTER_FIR",
        resource=f"FIR:{fir.CrimeNo}",
        case_id=fir.case_id,
        user_id=current_user.id,
        details=f"Registered FIR under station {fir.PoliceStationName}"
    )
    return {"message": "FIR registered and projected into Knowledge Graph successfully", "CrimeNo": fir.CrimeNo}

@router.get("/cross-linkages")
def get_cross_case_linkages(db: Session = Depends(get_db), current_user: User = Depends(require_role(["Supervisor", "Admin"]))):
    """Detect entities, phones, or suspects reappearing across multiple cases (Supervisor/Admin role)."""
    from sqlalchemy import func
    duplicates = db.query(Accused.AccusedName, func.count(Accused.CaseMasterID))\
                   .group_by(Accused.AccusedName)\
                   .having(func.count(Accused.CaseMasterID) > 1)\
                   .all()
                   
    linkages = []
    for name, count in duplicates:
        records = db.query(Accused).filter(Accused.AccusedName == name).all()
        cases_involved = [r.fir_ref.CrimeNo for r in records if r.fir_ref]
        linkages.append({
            "entity_name": name,
            "appearance_count": count,
            "crime_numbers": cases_involved,
            "risk_flag": "MULTI_CASE_SYNDICATE_OPERATIVE"
        })
    return linkages

@router.get("/{case_id}", response_model=CaseResponse)
def get_case_by_id(case_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Retrieve case details with case-level authorization check."""
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    is_privileged = normalize_role(current_user.role) in ("Administrator", "Senior Investigator", "Read-only Auditor")
    if not is_privileged and case.assigned_officer_id != current_user.id:
        raise HTTPException(status_code=403, detail="You are not assigned to this case.")
    return case

@router.put("/{case_id}", response_model=CaseResponse)
def update_case(
    case_id: int,
    case_update: CaseUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_mutation_allowed)
):
    """Update case details, status, priority, or reassign investigator."""
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    
    is_elevated = normalize_role(current_user.role) in ("Administrator", "Senior Investigator")
    if not is_elevated and case.assigned_officer_id != current_user.id:
        raise HTTPException(status_code=403, detail="You are not authorized to edit this case.")

    if case_update.case_title is not None:
        case.case_title = case_update.case_title
    if case_update.description is not None:
        case.description = case_update.description
    if case_update.status is not None:
        case.status = case_update.status
    if case_update.priority is not None:
        case.priority = case_update.priority
    if case_update.assigned_officer_id is not None:
        # Only Senior Investigator or Administrator can reassign cases
        if not is_elevated:
            raise HTTPException(status_code=403, detail="Only supervisors or administrators can reassign case officers.")
        case.assigned_officer_id = case_update.assigned_officer_id

    db.commit()
    db.refresh(case)

    AuditService.log_action(
        db=db,
        actor_username=current_user.username,
        action="UPDATE_CASE",
        resource=f"Case:{case.case_number}",
        case_id=case.id,
        user_id=current_user.id,
        details=f"Updated case status: {case.status}, priority: {case.priority}"
    )
    return case

@router.get("/{case_id}/notes", response_model=List[CaseNoteResponse])
def get_case_notes(
    case_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve case investigation notes."""
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    if current_user.role not in ["Supervisor", "Admin"] and case.assigned_officer_id != current_user.id:
        raise HTTPException(status_code=403, detail="You are not authorized to view notes for this case.")
    return db.query(CaseNote).filter(CaseNote.case_id == case_id).order_by(CaseNote.created_at.asc()).all()

@router.post("/{case_id}/notes", response_model=CaseNoteResponse)
def add_case_note(
    case_id: int,
    note_in: CaseNoteCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Add an investigator note to a case."""
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    if current_user.role not in ["Supervisor", "Admin"] and case.assigned_officer_id != current_user.id:
        raise HTTPException(status_code=403, detail="You are not authorized to add notes to this case.")

    note = CaseNote(
        case_id=case_id,
        user_id=current_user.id,
        author_name=current_user.full_name or current_user.username,
        note_text=note_in.note_text.strip()
    )
    db.add(note)
    db.commit()
    db.refresh(note)

    AuditService.log_action(
        db=db,
        actor_username=current_user.username,
        action="ADD_CASE_NOTE",
        resource=f"CaseNote:Case-{case.case_number}",
        case_id=case_id,
        user_id=current_user.id,
        details=f"Added investigation note to case {case.case_number}"
    )
    return note

@router.get("/{case_id}/docket")
def get_case_docket(
    case_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve complete consolidated docket for a case."""
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    if current_user.role not in ["Supervisor", "Admin"] and case.assigned_officer_id != current_user.id:
        raise HTTPException(status_code=403, detail="You are not authorized to view this case docket.")

    firs = db.query(CaseMaster).filter(CaseMaster.case_id == case_id).all()
    evidence = db.query(EvidenceFile).filter(EvidenceFile.case_id == case_id).all()
    notes = db.query(CaseNote).filter(CaseNote.case_id == case_id).order_by(CaseNote.created_at.desc()).all()
    leads = db.query(InvestigativeLead).filter(InvestigativeLead.case_id == case_id).order_by(InvestigativeLead.created_at.desc()).all()

    return {
        "case": {
            "id": case.id,
            "case_title": case.case_title,
            "case_number": case.case_number,
            "description": case.description,
            "status": case.status,
            "priority": case.priority,
            "assigned_officer_id": case.assigned_officer_id,
            "assigned_officer_name": case.assigned_officer.full_name if case.assigned_officer else "Unassigned",
            "created_at": str(case.created_at),
            "updated_at": str(case.updated_at)
        },
        "total_firs": len(firs),
        "firs": [{"CrimeNo": f.CrimeNo, "PoliceStationName": f.PoliceStationName, "DistrictName": f.DistrictName, "CrimeRegisteredDate": str(f.CrimeRegisteredDate)} for f in firs],
        "total_evidence_files": len(evidence),
        "evidence_files": [{"id": e.id, "file_name": e.file_name, "file_type": e.file_type, "file_size": e.file_size, "file_hash": e.file_hash, "uploaded_at": str(e.uploaded_at), "status": e.status} for e in evidence],
        "total_notes": len(notes),
        "notes": [{"id": n.id, "author_name": n.author_name, "note_text": n.note_text, "created_at": str(n.created_at)} for n in notes],
        "total_leads": len(leads),
        "leads": [{"id": l.id, "title": l.title, "category": l.category, "priority": l.priority, "confidence_score": l.confidence_score, "review_status": l.review_status} for l in leads]
    }
