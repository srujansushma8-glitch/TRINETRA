import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import (
    User, Case, InvestigativeLead, EvidenceFile, CDRRecord,
    BankTransaction, CaseMaster, AuditLog, GraphNode, GraphEdge
)
from app.schemas import InvestigativeLeadResponse, LeadReviewUpdateRequest
from app.auth.security import get_current_user, require_role, require_mutation_allowed, normalize_role
from app.services.analytics_service import AnalyticsService
from app.services.lead_service import LeadService
from app.services.graph_service import knowledge_graph
from app.services.audit_service import AuditService

router = APIRouter(prefix="/analytics", tags=["Graph Analytics & Investigative Leads"])

@router.get("/overview-stats")
def get_overview_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Returns authentic, calculated database metrics for the investigation command center:
    - total_cases, active_cases, closed_cases
    - total_evidence, processed_evidence, awaiting_evidence
    - total_leads, pending_leads, verified_leads, review_leads
    - verified_relationships, network_entities
    - suspicious_patterns count
    - total_bank_transactions, total_cdr_records
    """
    is_privileged = normalize_role(current_user.role) in ("Administrator", "Senior Investigator", "Read-only Auditor")

    if is_privileged:
        total_cases = db.query(Case).count()
        active_cases = db.query(Case).filter(Case.status != "Closed").count()
        closed_cases = db.query(Case).filter(Case.status == "Closed").count()
        total_evidence = db.query(EvidenceFile).count()
        processed_evidence = db.query(EvidenceFile).filter(EvidenceFile.status == "PROCESSED").count()
        awaiting_evidence = db.query(EvidenceFile).filter(EvidenceFile.status.in_(["UPLOADED", "PROCESSING", "AWAITING_REVIEW"])).count()
        total_leads = db.query(InvestigativeLead).count()
        pending_leads = db.query(InvestigativeLead).filter(InvestigativeLead.review_status == "PENDING").count()
        verified_leads = db.query(InvestigativeLead).filter(InvestigativeLead.review_status == "APPROVED").count()
        rejected_leads = db.query(InvestigativeLead).filter(InvestigativeLead.review_status == "REJECTED").count()
        under_review_leads = db.query(InvestigativeLead).filter(InvestigativeLead.review_status == "UNDER_REVIEW").count()
        total_transactions = db.query(BankTransaction).count()
        total_cdr = db.query(CDRRecord).count()
        total_firs = db.query(CaseMaster).count()
    else:
        assigned_case_ids = [c.id for c in db.query(Case.id).filter(Case.assigned_officer_id == current_user.id).all()]
        total_cases = len(assigned_case_ids)
        active_cases = db.query(Case).filter(Case.id.in_(assigned_case_ids), Case.status != "Closed").count()
        closed_cases = db.query(Case).filter(Case.id.in_(assigned_case_ids), Case.status == "Closed").count()
        total_evidence = db.query(EvidenceFile).filter(EvidenceFile.case_id.in_(assigned_case_ids)).count()
        processed_evidence = db.query(EvidenceFile).filter(EvidenceFile.case_id.in_(assigned_case_ids), EvidenceFile.status == "PROCESSED").count()
        awaiting_evidence = db.query(EvidenceFile).filter(EvidenceFile.case_id.in_(assigned_case_ids), EvidenceFile.status.in_(["UPLOADED", "PROCESSING", "AWAITING_REVIEW"])).count()
        total_leads = db.query(InvestigativeLead).filter(InvestigativeLead.case_id.in_(assigned_case_ids)).count()
        pending_leads = db.query(InvestigativeLead).filter(InvestigativeLead.case_id.in_(assigned_case_ids), InvestigativeLead.review_status == "PENDING").count()
        verified_leads = db.query(InvestigativeLead).filter(InvestigativeLead.case_id.in_(assigned_case_ids), InvestigativeLead.review_status == "APPROVED").count()
        rejected_leads = db.query(InvestigativeLead).filter(InvestigativeLead.case_id.in_(assigned_case_ids), InvestigativeLead.review_status == "REJECTED").count()
        under_review_leads = db.query(InvestigativeLead).filter(InvestigativeLead.case_id.in_(assigned_case_ids), InvestigativeLead.review_status == "UNDER_REVIEW").count()
        total_transactions = db.query(BankTransaction).filter(BankTransaction.case_id.in_(assigned_case_ids)).count()
        total_cdr = db.query(CDRRecord).filter(CDRRecord.case_id.in_(assigned_case_ids)).count()
        total_firs = db.query(CaseMaster).filter(CaseMaster.case_id.in_(assigned_case_ids)).count()

    recent_logs = db.query(AuditLog).order_by(AuditLog.id.desc()).limit(10).all()
    activity = [
        {
            "id": l.id,
            "action": l.action,
            "resource": l.resource,
            "actor": l.actor_username,
            "details": l.details,
            "timestamp": l.timestamp.isoformat() if l.timestamp else None
        }
        for l in recent_logs
    ]

    return {
        "total_cases": total_cases,
        "active_cases": active_cases,
        "closed_cases": closed_cases,
        "total_evidence": total_evidence,
        "processed_evidence": processed_evidence,
        "awaiting_evidence": awaiting_evidence,
        "total_leads": total_leads,
        "pending_leads": pending_leads,
        "verified_leads": verified_leads,
        "rejected_leads": rejected_leads,
        "under_review_leads": under_review_leads,
        "network_entities": network_entities,
        "verified_relationships": verified_relationships,
        "suspicious_patterns": suspicious_patterns,
        "total_bank_transactions": total_transactions,
        "total_cdr_records": total_cdr,
        "total_firs": total_firs,
        "recent_activity": activity
    }

@router.get("/influencers")
def get_network_influencers(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Ranks structurally important entities using PageRank, Betweenness, and Degree Centrality."""
    influencers = AnalyticsService.get_influencers()
    AuditService.log_action(
        db=db,
        actor_username=current_user.username,
        action="RUN_CENTRALITY_ANALYSIS",
        resource="ANALYTICS_INFLUENCERS",
        user_id=current_user.id,
        details=f"Calculated centrality ranking. Top influencer: {influencers[0]['name'] if influencers else 'None'}"
    )
    return influencers

@router.get("/communities")
def get_communities(current_user: User = Depends(get_current_user)):
    """Discovers sub-networks / clusters using greedy modularity / Louvain clustering."""
    return AnalyticsService.detect_communities()

@router.get("/anomalies")
def get_anomalies(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Detects suspicious patterns: rapid layering, communication bursts, multi-case syndicates."""
    anoms = AnalyticsService.detect_anomalies()
    AuditService.log_action(
        db=db,
        actor_username=current_user.username,
        action="DETECT_ANOMALIES",
        resource="ANALYTICS_ANOMALIES",
        user_id=current_user.id,
        details=f"Identified {len(anoms)} anomalies requiring investigative verification."
    )
    return anoms

@router.get("/predicted-links")
def get_predicted_links(current_user: User = Depends(get_current_user)):
    """Predicts candidate undisclosed associations using common neighbor & Adamic-Adar metrics."""
    return AnalyticsService.predict_links()

@router.get("/cross-source")
def get_cross_source_correlations(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Identify the same people and bank accounts corroborated across FIR, CDR, Bank, and Surveillance sources."""
    result = AnalyticsService.get_cross_source_correlations()
    AuditService.log_action(
        db=db,
        actor_username=current_user.username,
        action="CROSS_SOURCE_CORRELATION",
        resource="ANALYTICS_CROSS_SOURCE",
        user_id=current_user.id,
        details=(
            f"Cross-source fusion across {len(result['sources_active'])} sources: "
            f"{result['total_four_source_persons']} persons and {result['total_four_source_accounts']} accounts matched across all 4 sources."
        )
    )
    return result

@router.get("/leads")
def get_investigative_leads(
    case_id: Optional[int] = Query(None, description="Optional case ID filter"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve structured, explainable investigative leads with 6-factor confidence breakdown."""
    query = db.query(InvestigativeLead)
    if case_id is not None:
        case = db.query(Case).filter(Case.id == case_id).first()
        if not case:
            raise HTTPException(status_code=404, detail="Case not found.")
        if current_user.role not in ["Supervisor", "Admin"] and case.assigned_officer_id != current_user.id:
            raise HTTPException(status_code=403, detail="You are not assigned to this case.")
        leads = LeadService.get_leads_for_case(case_id, db)
    else:
        if current_user.role not in ["Supervisor", "Admin"]:
            assigned_case_ids = [c.id for c in db.query(Case.id).filter(Case.assigned_officer_id == current_user.id).all()]
            leads = db.query(InvestigativeLead).filter(InvestigativeLead.case_id.in_(assigned_case_ids)).order_by(InvestigativeLead.confidence_score.desc()).all()
            if not leads and assigned_case_ids:
                leads = LeadService.get_leads_for_case(assigned_case_ids[0], db)
        else:
            leads = db.query(InvestigativeLead).order_by(InvestigativeLead.confidence_score.desc()).all()
            if not leads:
                first_case = db.query(Case).first()
                if first_case:
                    leads = LeadService.get_leads_for_case(first_case.id, db)

    results = []
    for l in leads:
        conf_breakdown = {}
        if l.confidence_breakdown_json:
            try:
                conf_breakdown = json.loads(l.confidence_breakdown_json)
            except Exception:
                conf_breakdown = {}
        entities = []
        if l.identified_entities_json:
            try:
                entities = json.loads(l.identified_entities_json)
            except Exception:
                entities = []
        evidence_ids = []
        if l.supporting_evidence_ids_json:
            try:
                evidence_ids = json.loads(l.supporting_evidence_ids_json)
            except Exception:
                evidence_ids = []
        source_records = []
        if l.source_records_json:
            try:
                source_records = json.loads(l.source_records_json)
            except Exception:
                source_records = []

        results.append({
            "id": l.id,
            "case_id": l.case_id,
            "title": l.title,
            "category": l.category,
            "priority": l.priority,
            "confidence_score": l.confidence_score,
            "confidence_breakdown": conf_breakdown,
            "explanation": l.explanation,
            "identified_entities": entities,
            "supporting_evidence_ids": evidence_ids,
            "source_records": source_records,
            "detected_pattern": l.detected_pattern,
            "alternative_explanations": l.alternative_explanations,
            "limitations_or_missing_evidence": l.limitations_or_missing_evidence,
            "recommended_verification_steps": l.recommended_verification_steps,
            "review_status": l.review_status,
            "reviewed_by": l.reviewed_by,
            "reviewed_at": str(l.reviewed_at) if l.reviewed_at else None,
            "review_notes": l.review_notes,
            "created_at": str(l.created_at)
        })
    return results

@router.post("/leads/generate/{case_id}")
def generate_leads_for_case(
    case_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_mutation_allowed)
):
    """Trigger real lead discovery across evidence and knowledge graph for a case."""
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found.")
    is_elevated = normalize_role(current_user.role) in ("Administrator", "Senior Investigator")
    if not is_elevated and case.assigned_officer_id != current_user.id:
        raise HTTPException(status_code=403, detail="You are not authorized to analyze this case.")

    leads = LeadService.generate_leads_for_case(case_id, db)
    AuditService.log_action(
        db=db,
        actor_username=current_user.username,
        action="GENERATE_INVESTIGATIVE_LEADS",
        resource=f"Case:{case.case_number}",
        case_id=case_id,
        user_id=current_user.id,
        details=f"Generated {len(leads)} explainable investigative leads for case {case.case_number}"
    )
    return {"message": f"Generated {len(leads)} investigative leads successfully.", "count": len(leads)}

@router.put("/leads/{lead_id}/review")
def review_investigative_lead(
    lead_id: str,
    req: LeadReviewUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_mutation_allowed)
):
    """Human-in-the-loop review of an investigative lead (Supervisor, Senior Investigator, or assigned Investigator)."""
    lead = db.query(InvestigativeLead).filter(InvestigativeLead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found.")

    case = db.query(Case).filter(Case.id == lead.case_id).first()
    is_elevated = normalize_role(current_user.role) in ("Administrator", "Senior Investigator")
    if not is_elevated and (not case or case.assigned_officer_id != current_user.id):
        raise HTTPException(status_code=403, detail="You are not authorized to review leads for this case.")

    valid_statuses = {"PENDING", "APPROVED", "REJECTED", "UNDER_REVIEW"}
    if req.review_status not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid review status. Must be one of {valid_statuses}")

    updated = LeadService.update_lead_review(
        lead_id=lead_id,
        review_status=req.review_status,
        review_notes=req.review_notes,
        user=current_user,
        db=db
    )

    AuditService.log_action(
        db=db,
        actor_username=current_user.username,
        action="REVIEW_LEAD",
        resource=f"Lead:{lead_id}",
        case_id=lead.case_id,
        user_id=current_user.id,
        details=f"Lead marked as {req.review_status} by {current_user.username}. Notes: {req.review_notes or 'None'}"
    )
    return {"message": "Lead review status updated successfully.", "lead_id": lead_id, "status": req.review_status}
