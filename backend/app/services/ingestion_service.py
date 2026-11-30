import os
import csv
import re
from typing import Dict, Any, List, Optional
from pypdf import PdfReader
from sqlalchemy.orm import Session
from app.services.nlp_service import NLPService
from app.services.graph_service import knowledge_graph

def _neutralize_formula_injection(val: str) -> str:
    """Neutralize potential CSV formula injection (DDE / command execution attacks)."""
    if val and val.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + val
    return val

class IngestionService:
    @staticmethod
    def parse_pdf(file_path: str) -> Dict[str, Any]:
        """Extract text from PDF file and run NER."""
        text = ""
        reader = None
        try:
            reader = PdfReader(str(file_path))
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
        except Exception as e:
            text = f"Error reading PDF: {str(e)}"
            
        filename = os.path.basename(str(file_path))
        extracted = NLPService.extract_entities(text, source_record=filename)
        return {
            "raw_text": text,
            "entities": extracted,
            "metadata": {"pages": len(reader.pages) if reader and hasattr(reader, 'pages') else 0}
        }

    @staticmethod
    def parse_cdr_csv(file_path: str) -> Dict[str, Any]:
        """Parse and strictly validate Call Detail Record (CDR) CSV."""
        records = []
        unique_phones = set()
        validation_errors = []
        filename = os.path.basename(str(file_path))
        
        with open(str(file_path), mode="r", encoding="utf-8-sig", errors="replace") as f:
            reader = csv.DictReader(f)
            headers = [h.strip() for h in (reader.fieldnames or [])]
            required = {"caller_number", "receiver_number", "timestamp", "duration_sec"}
            missing = required - set(headers)
            if missing:
                raise ValueError(f"CDR CSV missing required columns: {', '.join(sorted(missing))}")

            for line_idx, row in enumerate(reader, start=2):
                raw_caller = row.get("caller_number", "").strip()
                raw_receiver = row.get("receiver_number", "").strip()
                raw_ts = row.get("timestamp", "").strip()
                raw_dur = row.get("duration_sec", "0").strip()
                cell_tower = _neutralize_formula_injection(row.get("cell_tower_id", "").strip())

                # Clean phone numbers
                caller = re.sub(r'\D', '', raw_caller)
                if caller.startswith("91") and len(caller) == 12:
                    caller = caller[2:]
                receiver = re.sub(r'\D', '', raw_receiver)
                if receiver.startswith("91") and len(receiver) == 12:
                    receiver = receiver[2:]

                # Validation checks
                if not (10 <= len(caller) <= 15) or not (10 <= len(receiver) <= 15):
                    validation_errors.append(f"Line {line_idx}: Invalid phone number length (caller='{raw_caller}', receiver='{raw_receiver}')")
                    continue

                try:
                    duration = int(raw_dur)
                    if duration < 0:
                        validation_errors.append(f"Line {line_idx}: Duration cannot be negative ('{raw_dur}')")
                        continue
                except ValueError:
                    validation_errors.append(f"Line {line_idx}: Duration must be integer ('{raw_dur}')")
                    continue

                unique_phones.add(caller)
                unique_phones.add(receiver)
                records.append({
                    "caller": caller,
                    "receiver": receiver,
                    "timestamp": raw_ts,
                    "duration_sec": duration,
                    "cell_tower_id": cell_tower or "TOWER-UNKNOWN",
                    "source": filename
                })
                    
        return {
            "records": records,
            "unique_phones": list(unique_phones),
            "total_calls": len(records),
            "validation_errors": validation_errors,
            "is_valid": len(records) > 0
        }

    @staticmethod
    def parse_bank_csv(file_path: str) -> Dict[str, Any]:
        """Parse and strictly validate Bank Transaction CSV."""
        transactions = []
        unique_accounts = set()
        validation_errors = []
        filename = os.path.basename(str(file_path))
        
        with open(str(file_path), mode="r", encoding="utf-8-sig", errors="replace") as f:
            reader = csv.DictReader(f)
            headers = [h.strip() for h in (reader.fieldnames or [])]
            required = {"from_account", "to_account", "amount", "timestamp"}
            missing = required - set(headers)
            if missing:
                raise ValueError(f"Bank CSV missing required columns: {', '.join(sorted(missing))}")

            for line_idx, row in enumerate(reader, start=2):
                from_acc = re.sub(r'[^A-Za-z0-9]', '', row.get("from_account", "").strip())
                to_acc = re.sub(r'[^A-Za-z0-9]', '', row.get("to_account", "").strip())
                raw_amt = row.get("amount", "0").strip().replace(",", "").replace("₹", "").replace("Rs.", "").replace("INR", "").strip()
                txn_type = _neutralize_formula_injection(row.get("txn_type", "IMPS").strip() or "IMPS")
                timestamp = row.get("timestamp", "").strip()
                reference = _neutralize_formula_injection(row.get("ref_no", "").strip() or f"TXN-L{line_idx}")

                if not (6 <= len(from_acc) <= 30) or not (6 <= len(to_acc) <= 30):
                    validation_errors.append(f"Line {line_idx}: Invalid account number length (from='{from_acc}', to='{to_acc}')")
                    continue

                if from_acc == to_acc:
                    validation_errors.append(f"Line {line_idx}: Sender and recipient accounts cannot be identical ('{from_acc}')")
                    continue

                try:
                    amount = float(raw_amt)
                    if amount <= 0:
                        validation_errors.append(f"Line {line_idx}: Amount must be positive ({amount})")
                        continue
                except ValueError:
                    validation_errors.append(f"Line {line_idx}: Invalid numeric amount '{raw_amt}'")
                    continue

                from_holder = _neutralize_formula_injection(row.get("from_holder", "").strip())
                to_holder = _neutralize_formula_injection(row.get("to_holder", "").strip())

                unique_accounts.add(from_acc)
                unique_accounts.add(to_acc)
                transactions.append({
                    "from_account": from_acc,
                    "to_account": to_acc,
                    "from_holder": from_holder,
                    "to_holder": to_holder,
                    "amount": round(amount, 2),
                    "txn_type": txn_type,
                    "timestamp": timestamp,
                    "ref_no": reference,
                    "source": filename
                })
                    
        return {
            "transactions": transactions,
            "unique_accounts": list(unique_accounts),
            "total_transactions": len(transactions),
            "validation_errors": validation_errors,
            "is_valid": len(transactions) > 0
        }

    @staticmethod
    def _split_multi_value(raw_val: str) -> List[str]:
        if not raw_val:
            return []
        return [item.strip() for item in re.split(r'[;|,]', raw_val) if item.strip()]

    @staticmethod
    def parse_surveillance_csv(file_path: str) -> Dict[str, Any]:
        """Parse and validate Field / CCTV / ANPR Surveillance Reports CSV."""
        reports = []
        unique_subjects = set()
        unique_accounts = set()
        unique_phones = set()
        unique_vehicles = set()
        validation_errors = []
        filename = os.path.basename(str(file_path))

        with open(str(file_path), mode="r", encoding="utf-8-sig", errors="replace") as f:
            reader = csv.DictReader(f)
            headers = [h.strip() for h in (reader.fieldnames or [])]
            required = {"report_id", "timestamp", "location", "subjects_observed", "summary"}
            missing = required - set(headers)
            if missing:
                raise ValueError(f"Surveillance CSV missing required columns: {', '.join(sorted(missing))}")

            for line_idx, row in enumerate(reader, start=2):
                report_id = _neutralize_formula_injection(row.get("report_id", "").strip())
                timestamp = row.get("timestamp", "").strip()
                location = _neutralize_formula_injection(row.get("location", "").strip())
                summary = _neutralize_formula_injection(row.get("summary", "").strip())
                surv_type = _neutralize_formula_injection(row.get("surveillance_type", "FIELD_SURVEILLANCE").strip() or "FIELD_SURVEILLANCE")
                cell_tower_id = _neutralize_formula_injection(row.get("cell_tower_id", "").strip())
                officer_unit = _neutralize_formula_injection(row.get("officer_unit", "Field Intelligence Unit").strip() or "Field Intelligence Unit")

                if not report_id or not timestamp or not location:
                    validation_errors.append(f"Line {line_idx}: Missing report_id, timestamp, or location")
                    continue

                subjects = IngestionService._split_multi_value(row.get("subjects_observed", ""))
                phones = [re.sub(r'\D', '', p) for p in IngestionService._split_multi_value(row.get("phones_intercepted", ""))]
                phones = [p[2:] if p.startswith("91") and len(p) == 12 else p for p in phones if 10 <= len(p) <= 15]
                accounts = [re.sub(r'[^A-Za-z0-9]', '', a) for a in IngestionService._split_multi_value(row.get("accounts_observed", ""))]
                accounts = [a for a in accounts if 6 <= len(a) <= 30]
                vehicles = [v.upper().replace(" ", "-") for v in IngestionService._split_multi_value(row.get("vehicles_sighted", ""))]

                # Also run NLP extraction on narrative summary to catch any embedded identifiers
                extracted = NLPService.extract_entities(summary, source_record=filename)
                for ph in extracted.get("phones", []):
                    if ph["value"] not in phones:
                        phones.append(ph["value"])
                for acc in extracted.get("bank_accounts", []):
                    if acc["value"] not in accounts:
                        accounts.append(acc["value"])
                for veh in extracted.get("vehicles", []):
                    if veh["value"] not in vehicles:
                        vehicles.append(veh["value"])

                unique_subjects.update(subjects)
                unique_phones.update(phones)
                unique_accounts.update(accounts)
                unique_vehicles.update(vehicles)

                reports.append({
                    "report_id": report_id,
                    "timestamp": timestamp,
                    "surveillance_type": surv_type,
                    "location": location,
                    "cell_tower_id": cell_tower_id,
                    "subjects_observed": subjects,
                    "phones_intercepted": phones,
                    "accounts_observed": accounts,
                    "vehicles_sighted": vehicles,
                    "officer_unit": officer_unit,
                    "summary": summary,
                    "source": filename
                })

        return {
            "reports": reports,
            "unique_subjects": list(unique_subjects),
            "unique_phones": list(unique_phones),
            "unique_accounts": list(unique_accounts),
            "unique_vehicles": list(unique_vehicles),
            "total_reports": len(reports),
            "validation_errors": validation_errors,
            "is_valid": len(reports) > 0
        }

    @staticmethod
    def project_surveillance_record(
        rec: Dict[str, Any],
        source_record: str = "SURVEILLANCE_REPORTS_2026.csv",
        file_checksum: Optional[str] = None,
        db: Optional[Session] = None
    ) -> int:
        """Project a single Surveillance Report and its cross-source links into the Knowledge Graph."""
        report_id = rec["report_id"]
        ts = rec.get("timestamp", "")
        surv_type = rec.get("surveillance_type", "FIELD_SURVEILLANCE")
        location = rec.get("location", "")
        cell_tower = rec.get("cell_tower_id", "")
        officer_unit = rec.get("officer_unit", "Field Intelligence Unit")
        summary = rec.get("summary", "")
        linked_count = 0

        # 1. SurveillanceReport Node
        knowledge_graph.add_entity(
            entity_id=report_id,
            label="SurveillanceReport",
            name=f"{report_id} ({surv_type})",
            metadata={
                "report_id": report_id,
                "timestamp": ts,
                "surveillance_type": surv_type,
                "location": location,
                "cell_tower_id": cell_tower,
                "officer_unit": officer_unit,
                "summary": summary,
                "data_source": "SURVEILLANCE",
                "source_record": source_record
            },
            db=db
        )
        linked_count += 1

        # 2. Location Node & RECORDED_AT edge (aligns with FIR Location IDs!)
        loc_id = None
        if location:
            loc_id = f"LOC-{location.replace(' ', '_').upper()}"
            knowledge_graph.add_entity(
                entity_id=loc_id,
                label="Location",
                name=location,
                metadata={"cell_tower_id": cell_tower, "data_source": "SURVEILLANCE", "source_record": source_record},
                db=db
            )
            knowledge_graph.add_relationship(
                source_id=report_id,
                target_id=loc_id,
                rel_type="RECORDED_AT",
                source_record=source_record,
                confidence=0.96,
                metadata={"timestamp": ts, "report_id": report_id, "cell_tower_id": cell_tower, "data_source": "SURVEILLANCE", "evidence_sha256": file_checksum},
                db=db
            )

        # 3. Subjects Observed -> Person nodes, SIGHTED_IN, SIGHTED_AT, and CO_LOCATED_WITH
        person_ids = []
        for subject in rec.get("subjects_observed", []):
            p_id = f"PERSON-{subject.replace(' ', '_').upper()}"
            person_ids.append(p_id)
            knowledge_graph.add_entity(
                entity_id=p_id,
                label="Person",
                name=subject,
                metadata={"data_source": "SURVEILLANCE", "source_record": source_record},
                db=db
            )
            knowledge_graph.add_relationship(
                source_id=p_id,
                target_id=report_id,
                rel_type="SIGHTED_IN",
                source_record=source_record,
                confidence=0.94,
                metadata={"timestamp": ts, "report_id": report_id, "surveillance_type": surv_type, "location": location, "data_source": "SURVEILLANCE", "evidence_sha256": file_checksum},
                db=db
            )
            if loc_id:
                knowledge_graph.add_relationship(
                    source_id=p_id,
                    target_id=loc_id,
                    rel_type="SIGHTED_AT",
                    source_record=source_record,
                    confidence=0.94,
                    metadata={"timestamp": ts, "report_id": report_id, "data_source": "SURVEILLANCE", "evidence_sha256": file_checksum},
                    db=db
                )
            linked_count += 1

        # Pairwise physical co-location between subjects observed together
        for i in range(len(person_ids)):
            for j in range(i + 1, len(person_ids)):
                knowledge_graph.add_relationship(
                    source_id=person_ids[i],
                    target_id=person_ids[j],
                    rel_type="CO_LOCATED_WITH",
                    source_record=source_record,
                    confidence=0.93,
                    metadata={"timestamp": ts, "report_id": report_id, "location": location, "data_source": "SURVEILLANCE", "evidence_sha256": file_checksum},
                    db=db
                )

        # 4. Phones Intercepted (IMSI / tower geofence)
        for phone in rec.get("phones_intercepted", []):
            knowledge_graph.add_entity(
                entity_id=phone,
                label="PhoneNumber",
                name=phone,
                metadata={"data_source": "SURVEILLANCE", "source_record": source_record},
                db=db
            )
            knowledge_graph.add_relationship(
                source_id=phone,
                target_id=report_id,
                rel_type="INTERCEPTED_IN",
                source_record=source_record,
                confidence=0.95,
                metadata={"timestamp": ts, "report_id": report_id, "cell_tower_id": cell_tower, "data_source": "SURVEILLANCE", "evidence_sha256": file_checksum},
                db=db
            )
            linked_count += 1

        # 5. Bank Accounts Observed (branch CCTV / ATM vestibule / hawala voucher)
        for acc in rec.get("accounts_observed", []):
            knowledge_graph.add_entity(
                entity_id=acc,
                label="BankAccount",
                name=f"A/C {acc[-4:]}",
                metadata={"account_number": acc, "data_source": "SURVEILLANCE", "source_record": source_record},
                db=db
            )
            knowledge_graph.add_relationship(
                source_id=acc,
                target_id=report_id,
                rel_type="OBSERVED_IN",
                source_record=source_record,
                confidence=0.92,
                metadata={"timestamp": ts, "report_id": report_id, "location": location, "data_source": "SURVEILLANCE", "evidence_sha256": file_checksum},
                db=db
            )
            linked_count += 1

        # 6. Vehicles Sighted (ANPR / field tail)
        for veh in rec.get("vehicles_sighted", []):
            knowledge_graph.add_entity(
                entity_id=veh,
                label="Vehicle",
                name=veh,
                metadata={"registration_plate": veh, "data_source": "SURVEILLANCE", "source_record": source_record},
                db=db
            )
            knowledge_graph.add_relationship(
                source_id=veh,
                target_id=report_id,
                rel_type="SIGHTED_IN",
                source_record=source_record,
                confidence=0.97,
                metadata={"timestamp": ts, "report_id": report_id, "location": location, "data_source": "SURVEILLANCE", "evidence_sha256": file_checksum},
                db=db
            )
            for p_id in person_ids:
                knowledge_graph.add_relationship(
                    source_id=p_id,
                    target_id=veh,
                    rel_type="OPERATED_VEHICLE",
                    source_record=source_record,
                    confidence=0.91,
                    metadata={"timestamp": ts, "report_id": report_id, "data_source": "SURVEILLANCE", "evidence_sha256": file_checksum},
                    db=db
                )
            linked_count += 1

        return linked_count
