from typing import Optional, List
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import AuditLog, User
from app.schemas import AuditLogResponse
from app.auth.security import get_current_user, require_role
from app.services.audit_service import AuditService

router = APIRouter(prefix="/audit", tags=["Tamper-Evident Audit Logging"])

@router.get("", response_model=List[AuditLogResponse])
def get_audit_trail(
    case_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["Supervisor", "Admin"]))
):
    query = db.query(AuditLog)
    if case_id is not None:
        query = query.filter(AuditLog.case_id == case_id)
    return query.order_by(AuditLog.id.desc()).limit(100).all()

@router.get("/verify")
def verify_hash_chain_integrity(
    case_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["Supervisor", "Admin"]))
):
    """Cryptographically verifies the SHA-256 hash chain for proof-of-tampering."""
    res = AuditService.verify_integrity(db, case_id)
    return res
