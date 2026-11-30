from typing import Optional
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User
from app.schemas import ShortestPathResponse
from app.auth.security import get_current_user
from app.services.graph_service import knowledge_graph
from app.services.audit_service import AuditService

router = APIRouter(prefix="/graph", tags=["Criminal Network Knowledge Graph"])

@router.get("/subgraph")
def get_subgraph(
    center_node: Optional[str] = Query(None, description="Optional root node to expand around"),
    depth: int = Query(2, description="Hop depth for ego graph exploration"),
    entity_filter: Optional[str] = Query(None, description="Filter by node label: Person, PhoneNumber, etc."),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    sub = knowledge_graph.get_subgraph(center_node=center_node, depth=depth, entity_filter=entity_filter)
    
    AuditService.log_action(
        db=db,
        actor_username=current_user.username,
        action="EXPLORE_GRAPH",
        resource=f"GraphQuery:center={center_node or 'ALL'}:depth={depth}",
        user_id=current_user.id,
        details=f"Retrieved subgraph containing {sub['total_nodes']} nodes and {sub['total_edges']} edges."
    )
    return sub

@router.get("/stats")
def get_graph_stats(current_user: User = Depends(get_current_user)):
    G = knowledge_graph.graph
    node_types = {}
    for _, data in G.nodes(data=True):
        lbl = data.get("label", "Unknown")
        node_types[lbl] = node_types.get(lbl, 0) + 1
        
    edge_types = {}
    for _, _, d in G.edges(data=True):
        t = d.get("type", "Unknown")
        edge_types[t] = edge_types.get(t, 0) + 1
        
    return {
        "total_nodes": len(G.nodes),
        "total_edges": len(G.edges),
        "node_breakdown": node_types,
        "edge_breakdown": edge_types
    }

@router.get("/path", response_model=ShortestPathResponse)
def get_shortest_path(
    source: str = Query(..., description="Source entity identifier or phone or account"),
    target: str = Query(..., description="Target entity identifier or phone or account"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Investigate evidence-supported shortest connection pathway between two entities."""
    path_result = knowledge_graph.find_shortest_path(source_id=source, target_id=target)
    
    AuditService.log_action(
        db=db,
        actor_username=current_user.username,
        action="SHORTEST_PATH_INVESTIGATION",
        resource=f"PathQuery:{source}->{target}",
        user_id=current_user.id,
        details=f"Path search between '{source}' and '{target}': found={path_result['found']}, hops={path_result['total_hops']}"
    )
    return path_result
