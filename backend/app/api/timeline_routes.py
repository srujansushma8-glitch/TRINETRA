from typing import Optional
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, Case
from app.auth.security import get_current_user
from app.services.timeline_service import TimelineService

router = APIRouter(prefix="/timeline", tags=["Timeline Reconstruction"])

@router.get("")
def get_timeline(
    case_id: Optional[int] = Query(None, description="Filter timeline by case ID"),
    entity_id: Optional[str] = Query(None, description="Filter timeline by entity ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve chronological timeline with case-level authorization check."""
    if case_id is not None:
        case = db.query(Case).filter(Case.id == case_id).first()
        if not case:
            raise HTTPException(status_code=404, detail="Case not found")
        if current_user.role not in ["Supervisor", "Admin"] and case.assigned_officer_id != current_user.id:
            raise HTTPException(status_code=403, detail="You are not assigned to this case.")
            
    return TimelineService.get_chronological_timeline(case_id=case_id, entity_id=entity_id)
