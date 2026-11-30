import re
import datetime
from typing import Optional
from sqlalchemy.orm import Session
from app.models import (
    CaseMaster, ComplainantDetails, Accused, Victim, ActSectionAssociation, ArrestSurrender
)
from app.services.graph_service import knowledge_graph
from app.services.nlp_service import NLPService

class FIRService:
    CRIME_NO_REGEX = re.compile(r'^\d{1}\d{4}\d{4}\d{4}\d{5}$')  # 18 digits

    @staticmethod
    def validate_crime_no(crime_no: str) -> bool:
        """Validates Karnataka Police Crime Number format: 18 digits."""
        return bool(FIRService.CRIME_NO_REGEX.match(crime_no.strip()))

    @staticmethod
    def extract_case_no_from_crime_no(crime_no: str) -> str:
        """Returns the last 9 digits representing Year + 5-digit running serial."""
        clean = crime_no.strip()
        return clean[-9:] if len(clean) >= 9 else clean

    @staticmethod
    def sync_fir_to_graph(fir: CaseMaster, db: Optional[Session] = None):
        """Projects a relational FIR and its entities into the Knowledge Graph."""
        fir_id = f"FIR-{fir.CrimeNo}"
        
        # 1. Add FIR Node
        knowledge_graph.add_entity(
            entity_id=fir_id,
            label="FIR",
            name=f"Crime No. {fir.CrimeNo}",
            metadata={
                "crime_no": fir.CrimeNo,
                "case_no": fir.CaseNo,
                "station": fir.PoliceStationName,
                "district": fir.DistrictName,
                "registered_date": str(fir.CrimeRegisteredDate),
                "crime_head": fir.CrimeMajorHead or "Uncategorized"
            },
            db=db
        )

        # 2. Add Accused Nodes & Edges
        for acc in fir.accused_list:
            person_id = f"PERSON-{acc.AccusedName.replace(' ', '_').upper()}"
            knowledge_graph.add_entity(
                entity_id=person_id,
                label="Person",
                name=acc.AccusedName,
                metadata={
                    "alias": acc.Alias or "",
                    "role": "Accused",
                    "gender": acc.GenderID,
                    "phone": acc.Phone or ""
                },
                db=db
            )
            # Edge: Person -> ACCUSED_IN -> FIR
            knowledge_graph.add_relationship(
                source_id=person_id,
                target_id=fir_id,
                rel_type="ACCUSED_IN",
                source_record=f"FIR_{fir.CrimeNo}",
                confidence=1.0,
                metadata={"designation": acc.PersonID},
                db=db
            )
            # If accused has phone, add phone node and OWNS relationship
            if acc.Phone:
                phone_id = acc.Phone.strip().replace("-", "")
                knowledge_graph.add_entity(
                    entity_id=phone_id,
                    label="PhoneNumber",
                    name=phone_id,
                    metadata={"provider": "AIRTEL_JIO_LOOKUP"},
                    db=db
                )
                knowledge_graph.add_relationship(
                    source_id=person_id,
                    target_id=phone_id,
                    rel_type="OWNS",
                    source_record=f"FIR_{fir.CrimeNo}",
                    confidence=0.95,
                    db=db
                )

        # 3. Add Complainant
        for comp in fir.complainants:
            comp_id = f"COMPLAINANT-{comp.ComplainantName.replace(' ', '_').upper()}"
            knowledge_graph.add_entity(
                entity_id=comp_id,
                label="Person",
                name=comp.ComplainantName,
                metadata={"role": "Complainant", "phone": comp.Phone or ""},
                db=db
            )
            knowledge_graph.add_relationship(
                source_id=comp_id,
                target_id=fir_id,
                rel_type="FILED_FIR",
                source_record=f"FIR_{fir.CrimeNo}",
                confidence=1.0,
                db=db
            )

        # 4. Add Incident Location
        if fir.DistrictName:
            loc_id = f"LOC-{fir.PoliceStationName.replace(' ', '_').upper()}"
            knowledge_graph.add_entity(
                entity_id=loc_id,
                label="Location",
                name=fir.PoliceStationName,
                metadata={"district": fir.DistrictName, "lat": fir.latitude, "lng": fir.longitude, "data_source": "FIR"},
                db=db
            )
            knowledge_graph.add_relationship(
                source_id=fir_id,
                target_id=loc_id,
                rel_type="OCCURRED_IN",
                source_record=f"FIR_{fir.CrimeNo}",
                confidence=1.0,
                metadata={"data_source": "FIR"},
                db=db
            )

        # 5. Extract & link Bank Accounts, Vehicles, and additional identifiers from BriefFacts via NLP
        if fir.BriefFacts:
            extracted = NLPService.extract_entities(fir.BriefFacts, source_record=f"FIR_{fir.CrimeNo}")
            facts_lower = fir.BriefFacts.lower()
            accused_lookup = [
                (f"PERSON-{acc.AccusedName.replace(' ', '_').upper()}", acc.AccusedName)
                for acc in fir.accused_list if acc.AccusedName
            ]

            # Link mentioned Bank Accounts to FIR and contextual accused operator
            for acc_ent in extracted.get("bank_accounts", []):
                acc_num = acc_ent["value"]
                knowledge_graph.add_entity(
                    entity_id=acc_num,
                    label="BankAccount",
                    name=f"A/C {acc_num[-4:]}",
                    metadata={"account_number": acc_num, "data_source": "FIR", "source_record": f"FIR_{fir.CrimeNo}"},
                    db=db
                )
                knowledge_graph.add_relationship(
                    source_id=fir_id,
                    target_id=acc_num,
                    rel_type="MENTIONS_ACCOUNT",
                    source_record=f"FIR_{fir.CrimeNo}",
                    confidence=acc_ent.get("confidence", 0.90),
                    metadata={"data_source": "FIR"},
                    db=db
                )
                # Check if BriefFacts ties this account to a specific accused (e.g. "operated by X", "owned by X", "registered under X")
                acc_span_pos = facts_lower.find(acc_num.lower())
                linked_owner = False
                for p_id, p_name in accused_lookup:
                    p_pos = facts_lower.find(p_name.lower())
                    if acc_span_pos != -1 and p_pos != -1 and abs(p_pos - acc_span_pos) <= 85:
                        knowledge_graph.add_relationship(
                            source_id=p_id,
                            target_id=acc_num,
                            rel_type="OPERATES_ACCOUNT",
                            source_record=f"FIR_{fir.CrimeNo}",
                            confidence=0.92,
                            metadata={"data_source": "FIR", "context": "FIR BriefFacts attribution"},
                            db=db
                        )
                        linked_owner = True
                # If FIR names a single primary accused alongside an extortion destination account, link A1
                if not linked_owner and len(accused_lookup) >= 1 and "ransom" in facts_lower:
                    knowledge_graph.add_relationship(
                        source_id=accused_lookup[0][0],
                        target_id=acc_num,
                        rel_type="OPERATES_ACCOUNT",
                        source_record=f"FIR_{fir.CrimeNo}",
                        confidence=0.85,
                        metadata={"data_source": "FIR", "context": "Ransom destination account in FIR"},
                        db=db
                    )

            # Link mentioned Vehicles to FIR and accused suspects
            for veh_ent in extracted.get("vehicles", []):
                plate = veh_ent["value"]
                knowledge_graph.add_entity(
                    entity_id=plate,
                    label="Vehicle",
                    name=plate,
                    metadata={"registration_plate": plate, "data_source": "FIR", "source_record": f"FIR_{fir.CrimeNo}"},
                    db=db
                )
                knowledge_graph.add_relationship(
                    source_id=fir_id,
                    target_id=plate,
                    rel_type="MENTIONS_VEHICLE",
                    source_record=f"FIR_{fir.CrimeNo}",
                    confidence=veh_ent.get("confidence", 0.95),
                    metadata={"data_source": "FIR"},
                    db=db
                )
                for p_id, _ in accused_lookup:
                    knowledge_graph.add_relationship(
                        source_id=p_id,
                        target_id=plate,
                        rel_type="USES_VEHICLE",
                        source_record=f"FIR_{fir.CrimeNo}",
                        confidence=0.88,
                        metadata={"data_source": "FIR"},
                        db=db
                    )
