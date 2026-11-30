from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User
from app.auth.security import get_current_user
from app.services.nl_query_service import NLQueryService
from app.services.graph_service import knowledge_graph
from app.services.audit_service import AuditService

router = APIRouter(prefix="/query", tags=["Natural Language Graph Query"])

class QueryRequest(BaseModel):
    query_text: str

@router.post("")
def execute_natural_language_query(
    req: QueryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = NLQueryService.process_query(req.query_text, knowledge_graph)
    
    AuditService.log_action(
        db=db,
        actor_username=current_user.username,
        action="NL_GRAPH_QUERY",
        resource="QUERY_PROCESSOR",
        user_id=current_user.id,
        details=f"NL Query: '{req.query_text}'. Matched intent: {result.get('matched_intent')}"
    )
    return result
