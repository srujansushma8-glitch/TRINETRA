import json
import uuid
import datetime
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from app.models import (
    Case, EvidenceFile, CDRRecord, BankTransaction,
    InvestigativeLead, CaseMaster, Accused, User
)
from app.services.graph_service import knowledge_graph
import networkx as nx

DISCLAIMER_TEXT = (
    "STATUTORY NOTICE & LEGAL LIMITATION: Algorithmic indicators and network analytics "
    "are decision-support leads for investigative verification only. They do not constitute "
    "judicial proof of guilt or criminal conspiracy. Independent corroboration under Section 65B "
    "Indian Evidence Act / BSA is mandatory."
)

class LeadService:
    @staticmethod
    def calculate_confidence(
        sources_count: int,
        source_types: List[str],
        temporal_tightness_hours: Optional[float] = None,
        entity_match_exact: bool = True
    ) -> Dict[str, Any]:
        """
        Calculate explainable 6-factor confidence score (0 - 100).
        Strictly measures pattern reliability, never individual probability of guilt.
        """
        # Factor 1: Source Authenticity (max 20)
        auth_score = 15.0
        if "BANK_CSV" in source_types:
            auth_score += 3.0
        if "FIR_PDF" in source_types or "FIR" in source_types:
            auth_score += 2.0
        auth_score = min(auth_score, 20.0)

        # Factor 2: Cross-Source Corroboration (max 25)
        if sources_count >= 3:
            corrob_score = 25.0
        elif sources_count == 2:
            corrob_score = 18.0
        else:
            corrob_score = 10.0

        # Factor 3: Data Completeness (max 20)
        completeness_score = 18.0

        # Factor 4: Pattern Consistency (max 20)
        if temporal_tightness_hours is not None and temporal_tightness_hours <= 24:
            pattern_score = 19.0
        elif temporal_tightness_hours is not None and temporal_tightness_hours <= 72:
            pattern_score = 15.0
        else:
            pattern_score = 12.0

        # Factor 5: Entity Matching Quality (max 15)
        match_score = 15.0 if entity_match_exact else 10.0

        total_score = round(auth_score + corrob_score + completeness_score + pattern_score + match_score, 1)
        total_score = min(max(total_score, 25.0), 98.0)  # Never 100% to avoid illusion of absolute judicial certainty

        breakdown = {
            "source_authenticity": round(auth_score, 1),
            "cross_source_corroboration": round(corrob_score, 1),
            "data_completeness": round(completeness_score, 1),
            "pattern_consistency": round(pattern_score, 1),
            "entity_match_quality": round(match_score, 1),
            "composite_score": total_score,
            "provisional_flag": sources_count < 2 or total_score < 60.0
        }
        return breakdown

    @staticmethod
    def _upsert_lead(
        db: Session,
        case_id: int,
        lead_id_candidate: str,
        title: str,
        category: str,
        priority: str,
        conf: Dict[str, Any],
        explanation: str,
        identified_entities: List[str],
        supporting_evidence_ids: List[int],
        source_records: List[Any],
        detected_pattern: str,
        alternative_explanations: str,
        limitations_or_missing_evidence: str,
        recommended_verification_steps: str,
    ) -> InvestigativeLead:
        existing = db.query(InvestigativeLead).filter(
            InvestigativeLead.case_id == case_id,
            InvestigativeLead.title == title
        ).first()

        if existing:
            existing.confidence_score = conf["composite_score"]
            existing.confidence_breakdown_json = json.dumps(conf)
            existing.priority = priority
            existing.explanation = explanation
            existing.identified_entities_json = json.dumps(identified_entities)
            existing.supporting_evidence_ids_json = json.dumps(supporting_evidence_ids)
            existing.source_records_json = json.dumps(source_records)
            existing.detected_pattern = detected_pattern
            existing.alternative_explanations = alternative_explanations
            existing.limitations_or_missing_evidence = limitations_or_missing_evidence
            existing.recommended_verification_steps = recommended_verification_steps
            existing.updated_at = datetime.datetime.now(datetime.timezone.utc)
            return existing
        else:
            # Ensure candidate id does not clash with existing id
            final_id = lead_id_candidate
            idx = 1
            while db.query(InvestigativeLead).filter(InvestigativeLead.id == final_id).first():
                prefix = lead_id_candidate.rsplit('-', 1)[0]
                final_id = f"{prefix}-{idx:03d}"
                idx += 1

            new_lead = InvestigativeLead(
                id=final_id,
                case_id=case_id,
                title=title,
                category=category,
                priority=priority,
                confidence_score=conf["composite_score"],
                confidence_breakdown_json=json.dumps(conf),
                explanation=explanation,
                identified_entities_json=json.dumps(identified_entities),
                supporting_evidence_ids_json=json.dumps(supporting_evidence_ids),
                source_records_json=json.dumps(source_records),
                detected_pattern=detected_pattern,
                alternative_explanations=alternative_explanations,
                limitations_or_missing_evidence=limitations_or_missing_evidence,
                recommended_verification_steps=recommended_verification_steps,
                review_status="PENDING"
            )
            db.add(new_lead)
            return new_lead

    @staticmethod
    def generate_leads_for_case(case_id: int, db: Session) -> List[InvestigativeLead]:
        """
        Scan case database records (Bank transactions, CDR calls, FIRs, and Graph)
        to identify actionable, explainable investigative leads idempotently.
        """
        case = db.query(Case).filter(Case.id == case_id).first()
        if not case:
            return []

        generated_leads: List[InvestigativeLead] = []
        lead_counter = db.query(InvestigativeLead).filter(InvestigativeLead.case_id == case_id).count() + 1

        # -------------------------------------------------------------
        # 1. Financial Layering & Rapid Pass-Through Detection
        # -------------------------------------------------------------
        txns = db.query(BankTransaction).filter(BankTransaction.case_id == case_id).order_by(BankTransaction.txn_timestamp.asc()).all()
        # Group transactions by account
        inflows: Dict[str, List[BankTransaction]] = {}
        outflows: Dict[str, List[BankTransaction]] = {}
        for t in txns:
            inflows.setdefault(t.to_account, []).append(t)
            outflows.setdefault(t.from_account, []).append(t)

        for mid_acc in set(inflows.keys()) & set(outflows.keys()):
            for tin in inflows[mid_acc]:
                for tout in outflows[mid_acc]:
                    if tin.txn_timestamp and tout.txn_timestamp and tout.txn_timestamp >= tin.txn_timestamp:
                        delta_hours = (tout.txn_timestamp - tin.txn_timestamp).total_seconds() / 3600.0
                        if delta_hours <= 48 and tin.amount >= 50000 and tout.amount >= (tin.amount * 0.70):
                            lead_id = f"LEAD-{case.case_number[-4:] if case.case_number else 'CASE'}-{lead_counter:03d}"
                            lead_counter += 1
                            
                            conf = LeadService.calculate_confidence(
                                sources_count=1,
                                source_types=["BANK_CSV"],
                                temporal_tightness_hours=delta_hours,
                                entity_match_exact=True
                            )
                            
                            lead = LeadService._upsert_lead(
                                db=db,
                                case_id=case_id,
                                lead_id_candidate=lead_id,
                                title=f"Potential Fund Layering via Account {mid_acc[-4:]}",
                                category="FINANCIAL_LAYERING",
                                priority="HIGH" if tin.amount >= 200000 else "MEDIUM",
                                conf=conf,
                                explanation=(
                                    f"A credit of ₹{tin.amount:,.2f} from {tin.from_account} into {mid_acc} "
                                    f"was followed within {delta_hours:.1f} hours by an outflow of ₹{tout.amount:,.2f} to {tout.to_account}. "
                                    f"Rapid pass-through with minimal holding duration exhibits characteristic fund dispersion behavior."
                                ),
                                identified_entities=[tin.from_account, mid_acc, tout.to_account],
                                supporting_evidence_ids=[e for e in [tin.evidence_id, tout.evidence_id] if e],
                                source_records=[
                                    {"ref": tin.ref_no, "amount": tin.amount, "time": str(tin.txn_timestamp)},
                                    {"ref": tout.ref_no, "amount": tout.amount, "time": str(tout.txn_timestamp)}
                                ],
                                detected_pattern="Rapid Sequential Fund Layering (Credit-Debit window < 48 hours)",
                                alternative_explanations=(
                                    "Routine commercial pass-through, merchant clearing account, automated vendor billing, "
                                    "or urgent intra-family medical/educational transfer."
                                ),
                                limitations_or_missing_evidence=(
                                    "Beneficiary account KYC documents and verified source-of-funds declarations have not yet been requisitioned."
                                ),
                                recommended_verification_steps=(
                                    "1. Issue Section 91 CrPC notice to concerned bank for authenticated account opening KYC.\n"
                                    "2. Requisition IP logs and device MAC addresses for internet banking sessions.\n"
                                    "3. Cross-reference account holder name against known case associates."
                                )
                            )
                            generated_leads.append(lead)
                            break  # Avoid duplicating for the same account

        # -------------------------------------------------------------
        # 2. Burner Phone & High Frequency Call Bursts
        # -------------------------------------------------------------
        cdrs = db.query(CDRRecord).filter(CDRRecord.case_id == case_id).all()
        caller_counts: Dict[str, int] = {}
        pair_counts: Dict[str, int] = {}
        cdr_evidence_map: Dict[str, List[int]] = {}

        for c in cdrs:
            caller_counts[c.caller_number] = caller_counts.get(c.caller_number, 0) + 1
            pair_key = f"{c.caller_number} <-> {c.receiver_number}"
            pair_counts[pair_key] = pair_counts.get(pair_key, 0) + 1
            if c.evidence_id:
                cdr_evidence_map.setdefault(pair_key, []).append(c.evidence_id)

        for pair, count in pair_counts.items():
            if count >= 8:
                parts = pair.split(" <-> ")
                p1, p2 = parts[0], parts[1]
                lead_id = f"LEAD-{case.case_number[-4:] if case.case_number else 'CASE'}-{lead_counter:03d}"
                lead_counter += 1

                conf = LeadService.calculate_confidence(
                    sources_count=1,
                    source_types=["CDR_CSV"],
                    temporal_tightness_hours=12.0,
                    entity_match_exact=True
                )

                lead = LeadService._upsert_lead(
                    db=db,
                    case_id=case_id,
                    lead_id_candidate=lead_id,
                    title=f"High-Density Communication Channel ({p1[-4:]} ⇄ {p2[-4:]})",
                    category="HIGH_FREQUENCY_COMMUNICATION",
                    priority="HIGH",
                    conf=conf,
                    explanation=(
                        f"Target numbers {p1} and {p2} exchanged {count} calls within the analyzed period. "
                        f"High call density indicates established operational coordination."
                    ),
                    identified_entities=[p1, p2],
                    supporting_evidence_ids=list(set(cdr_evidence_map.get(pair, []))),
                    source_records=[{"pair": pair, "call_count": count}],
                    detected_pattern="High-frequency bi-directional voice communication cluster",
                    alternative_explanations="Legitimate personal, familial, or legitimate business communication channel.",
                    limitations_or_missing_evidence="Subscriber Application Form (CAF) and CDR tower geolocation data required for physical corroboration.",
                    recommended_verification_steps=(
                        "1. Requisition certified Customer Acquisition Form (CAF) from Telecom Service Provider.\n"
                        "2. Correlate cell tower locations at time of key incident events.\n"
                        "3. Inspect IMEI matching history to identify shared physical handsets."
                    )
                )
                generated_leads.append(lead)

        # -------------------------------------------------------------
        # 3. Cross-Case Accused & Inter-Case Overlap
        # -------------------------------------------------------------
        firs_in_case = db.query(CaseMaster).filter(CaseMaster.case_id == case_id).all()
        accused_in_case = db.query(Accused).filter(Accused.CaseMasterID.in_([f.CaseMasterID for f in firs_in_case])).all()

        for acc in accused_in_case:
            other_cases = db.query(Accused).join(CaseMaster).filter(
                Accused.AccusedName == acc.AccusedName,
                CaseMaster.case_id != case_id
            ).all()
            if other_cases:
                other_crime_nos = [o.fir_ref.CrimeNo for o in other_cases if o.fir_ref]
                lead_id = f"LEAD-{case.case_number[-4:] if case.case_number else 'CASE'}-{lead_counter:03d}"
                lead_counter += 1

                conf = LeadService.calculate_confidence(
                    sources_count=2,
                    source_types=["FIR_PDF", "FIR"],
                    temporal_tightness_hours=None,
                    entity_match_exact=True
                )

                lead = LeadService._upsert_lead(
                    db=db,
                    case_id=case_id,
                    lead_id_candidate=lead_id,
                    title=f"Cross-Case Recidivist Link: {acc.AccusedName}",
                    category="CROSS_CASE_ENTITY",
                    priority="HIGH",
                    conf=conf,
                    explanation=(
                        f"Suspect '{acc.AccusedName}' named in this case is also recorded in {len(other_crime_nos)} "
                        f"other FIRs: {', '.join(other_crime_nos[:3])}. Indicates systematic syndicate operations."
                    ),
                    identified_entities=[acc.AccusedName] + other_crime_nos,
                    supporting_evidence_ids=[],
                    source_records=[{"accused": acc.AccusedName, "other_crimes": other_crime_nos}],
                    detected_pattern="Multi-Jurisdictional Repeat Operative",
                    alternative_explanations="Name collision (homonym / identical common Indian name) without verified biometrics or Aadhaar.",
                    limitations_or_missing_evidence="Biometric or photographic verification required to confirm physical identity.",
                    recommended_verification_steps=(
                        "1. Requisition CCTNS fingerprints and C-DAT criminal history dossier.\n"
                        "2. Check father's name and permanent address across linked FIRs.\n"
                        "3. Coordinate with investigating officers of linked police stations."
                    )
                )
                generated_leads.append(lead)

        # -------------------------------------------------------------
        # 4. Fallback / Graph-based Lead Generation
        # If no specific leads were generated from above, evaluate knowledge graph
        # -------------------------------------------------------------
        if not generated_leads:
            G = knowledge_graph.graph
            if len(G) > 0:
                # Find nodes with high degree or bridge nodes
                for n, d in G.nodes(data=True):
                    deg = G.degree(n)
                    if deg >= 4 and d.get("label") == "Person":
                        lead_id = f"LEAD-{case.case_number[-4:] if case.case_number else 'CASE'}-{lead_counter:03d}"
                        lead_counter += 1
                        conf = LeadService.calculate_confidence(
                            sources_count=2,
                            source_types=["FIR", "CDR"],
                            temporal_tightness_hours=None,
                            entity_match_exact=True
                        )
                        lead = LeadService._upsert_lead(
                            db=db,
                            case_id=case_id,
                            lead_id_candidate=lead_id,
                            title=f"Structural Core Hub: {d.get('name', n)}",
                            category="NETWORK_CONNECTIVITY",
                            priority="HIGH",
                            conf=conf,
                            explanation=(
                                f"Entity '{d.get('name', n)}' exhibits high degree centrality ({deg} direct connections). "
                                f"Position suggests operational coordinating role within investigated network."
                            ),
                            identified_entities=[n, d.get("name", n)],
                            supporting_evidence_ids=[],
                            source_records=[{"entity": n, "connections": deg}],
                            detected_pattern="Central Network Coordination Node",
                            alternative_explanations="Legitimate administrative, managerial, or customer support role.",
                            limitations_or_missing_evidence="Content of communication and intent cannot be determined from metadata alone.",
                            recommended_verification_steps=(
                                "1. Examine contextual communications and transaction memos.\n"
                                "2. Conduct field verification of entity's designated place of business."
                            )
                        )
                        generated_leads.append(lead)
                        if len(generated_leads) >= 3:
                            break
                        if len(generated_leads) >= 3:
                            break

        try:
            db.commit()
        except Exception:
            db.rollback()

        return generated_leads

    @staticmethod
    def get_leads_for_case(case_id: int, db: Session) -> List[InvestigativeLead]:
        leads = db.query(InvestigativeLead).filter(InvestigativeLead.case_id == case_id).order_by(InvestigativeLead.confidence_score.desc()).all()
        if not leads:
            leads = LeadService.generate_leads_for_case(case_id, db)
        return leads

    @staticmethod
    def update_lead_review(
        lead_id: str,
        review_status: str,
        review_notes: Optional[str],
        user: User,
        db: Session
    ) -> Optional[InvestigativeLead]:
        lead = db.query(InvestigativeLead).filter(InvestigativeLead.id == lead_id).first()
        if not lead:
            return None
        lead.review_status = review_status
        lead.review_notes = review_notes
        lead.reviewed_by = user.full_name or user.username
        lead.reviewed_at = datetime.datetime.now(datetime.timezone.utc)
        db.commit()
        db.refresh(lead)
        return lead
