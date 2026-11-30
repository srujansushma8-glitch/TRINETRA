import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import CandidateEntityMerge, User, Accused
from app.auth.security import get_current_user, require_role
from app.services.nlp_service import NLPService
from app.services.graph_service import knowledge_graph
from app.services.audit_service import AuditService

router = APIRouter(prefix="/entities", tags=["Entity Resolution & Identity Management"])

@router.get("/candidates")
def get_merge_candidates(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Return identity resolution candidates flagged for human verification."""
    # Seed default demonstration candidates if table empty
    count = db.query(CandidateEntityMerge).count()
    if count == 0:
        demo_candidates = [
            CandidateEntityMerge(
                entity_type="Person",
                source_name="Vicky Malhotra",
                target_name="Vikram Malhotra",
                match_score=0.88,
                matching_evidence="Associated with common vehicle KA-01-AB-1234 and phone 9886012345 in Koramangala FIRs",
                status="PENDING"
            ),
            CandidateEntityMerge(
                entity_type="Person",
                source_name="Sammy",
                target_name="Sameer Khan",
                match_score=0.91,
                matching_evidence="Same registered IMPS bank account 987654321001 mentioned in cyber and hawala records",
                status="PENDING"
            ),
            CandidateEntityMerge(
                entity_type="Person",
                source_name="Raja Gowda",
                target_name="Rajesh Gowda",
                match_score=0.85,
                matching_evidence="Identical motorcycle KA-03-XY-9988 used in Indiranagar and Whitefield extortion",
                status="PENDING"
            )
        ]
        db.add_all(demo_candidates)
        db.commit()
        
    return db.query(CandidateEntityMerge).all()

@router.post("/merge/{candidate_id}")
def approve_or_reject_merge(
    candidate_id: int,
    action: str = Query(..., description="APPROVE or REJECT"),
    reason: Optional[str] = Query(None, description="Optional supervisor justification note"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["Supervisor", "Admin"]))
):
    """Enforces human-in-the-loop: only an authorized Supervisor/Admin can approve or reject identity merges."""
    cand = db.query(CandidateEntityMerge).filter(CandidateEntityMerge.id == candidate_id).first()
    if not cand:
        raise HTTPException(status_code=404, detail="Merge candidate not found")
        
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    if action.upper() == "APPROVE":
        cand.status = "APPROVED"
        cand.reviewed_by = current_user.username
        cand.reviewed_at = now_utc
        if reason:
            cand.matching_evidence = f"{cand.matching_evidence} | Supervisor Approval Note: {reason}"
        db.commit()
        
        # Link in knowledge graph with explicit alias / resolved edge and persist
        s_id = f"PERSON-{cand.source_name.replace(' ', '_').upper()}"
        t_id = f"PERSON-{cand.target_name.replace(' ', '_').upper()}"
        
        # Ensure source and target exist
        knowledge_graph.add_entity(s_id, "Person", cand.source_name, metadata={"alias_of": t_id}, db=db)
        knowledge_graph.add_entity(t_id, "Person", cand.target_name, metadata={"resolved_alias": cand.source_name}, db=db)
        
        knowledge_graph.add_relationship(
            source_id=s_id,
            target_id=t_id,
            rel_type="RESOLVED_IDENTITY_MERGE",
            source_record="HUMAN_SUPERVISOR_APPROVAL",
            confidence=1.0,
            metadata={"approved_by": current_user.username, "score": cand.match_score, "note": reason or ""},
            db=db
        )
        
        AuditService.log_action(
            db=db,
            actor_username=current_user.username,
            action="APPROVE_ENTITY_MERGE",
            resource=f"Merge:{cand.source_name}->{cand.target_name}",
            user_id=current_user.id,
            details=f"Supervisor approved merge with match score {cand.match_score}. Note: {reason or 'Approved'}"
        )
        return {
            "status": cand.status,
            "candidate_id": cand.id,
            "message": f"Successfully approved and merged '{cand.source_name}' into '{cand.target_name}'."
        }
        
    elif action.upper() == "REJECT":
        cand.status = "REJECTED"
        cand.reviewed_by = current_user.username
        cand.reviewed_at = now_utc
        if reason:
            cand.matching_evidence = f"{cand.matching_evidence} | Rejection Reason: {reason}"
        db.commit()
        
        AuditService.log_action(
            db=db,
            actor_username=current_user.username,
            action="REJECT_ENTITY_MERGE",
            resource=f"Merge:{cand.source_name}->{cand.target_name}",
            user_id=current_user.id,
            details=f"Supervisor rejected proposed entity identity merge. Justification: {reason or 'Insufficient evidence'}"
        )
        return {
            "status": cand.status,
            "candidate_id": cand.id,
            "message": f"Rejected identity merge for '{cand.source_name}'."
        }
    else:
        raise HTTPException(status_code=400, detail="Action must be 'APPROVE' or 'REJECT'")

@router.post("/discover-candidates")
def discover_identity_merge_candidates(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["Supervisor", "Admin"]))
):
    """Scan existing accused names in database and graph to detect unreviewed candidate entity resolution pairs."""
    accused_names = list({a.AccusedName for a in db.query(Accused).all() if a.AccusedName})
    new_candidates = 0

    for i in range(len(accused_names)):
        for j in range(i + 1, len(accused_names)):
            name_a = accused_names[i]
            name_b = accused_names[j]
            score = NLPService.resolve_person_identity(name_a, name_b)
            if score >= 0.80:
                # Check if candidate already registered
                existing = db.query(CandidateEntityMerge).filter(
                    ((CandidateEntityMerge.source_name == name_a) & (CandidateEntityMerge.target_name == name_b)) |
                    ((CandidateEntityMerge.source_name == name_b) & (CandidateEntityMerge.target_name == name_a))
                ).first()
                if not existing:
                    cand = CandidateEntityMerge(
                        entity_type="Person",
                        source_name=name_a,
                        target_name=name_b,
                        match_score=score,
                        matching_evidence=f"Automated phonetic and token similarity analysis (Score: {score:.2f})",
                        status="PENDING"
                    )
                    db.add(cand)
                    new_candidates += 1

    if new_candidates > 0:
        db.commit()

    return {"message": f"Scanned {len(accused_names)} entity names and identified {new_candidates} new candidates.", "new_candidates_count": new_candidates}
