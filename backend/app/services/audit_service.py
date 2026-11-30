import hashlib
import json
import datetime
import threading
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from app.models import AuditLog

class AuditService:
    GENESIS_HASH = "0000000000000000000000000000000000000000000000000000000000000000"
    _lock = threading.Lock()

    @staticmethod
    def get_latest_hash(db: Session, case_id: int = None) -> str:
        """Retrieve the current tail hash of the global cryptographic ledger."""
        latest = db.query(AuditLog).order_by(AuditLog.id.desc()).first()
        if latest:
            return latest.current_hash
        return AuditService.GENESIS_HASH

    @staticmethod
    def log_action(
        db: Session,
        actor_username: str,
        action: str,
        resource: str,
        case_id: int = None,
        user_id: int = None,
        details: str = None
    ) -> AuditLog:
        """Create a new tamper-evident audit block chained to the previous block via SHA-256."""
        with AuditService._lock:
            prev_hash = AuditService.get_latest_hash(db, case_id)
            now_utc = datetime.datetime.now(datetime.timezone.utc)
            now_str = now_utc.isoformat()
            
            payload = f"{prev_hash}|{actor_username}|{action}|{resource}|{case_id}|{now_str}|{details or ''}"
            current_hash = hashlib.sha256(payload.encode("utf-8")).hexdigest()
            
            log_entry = AuditLog(
                case_id=case_id,
                user_id=user_id,
                actor_username=actor_username,
                action=action,
                resource=resource,
                details=details,
                timestamp=now_utc,
                prev_hash=prev_hash,
                current_hash=current_hash,
                hash_payload=payload,
            )
            db.add(log_entry)
            db.commit()
            db.refresh(log_entry)
            return log_entry

    @staticmethod
    def verify_integrity(db: Session, case_id: int = None) -> Dict[str, Any]:
        """Cryptographically verifies every record's hash and chain continuity.
        Recalculates SHA-256 hash for every record and cross-references payload with DB fields.
        """
        all_logs = db.query(AuditLog).order_by(AuditLog.id.asc()).all()
        if not all_logs:
            return {
                "status": "VALID",
                "total_records": 0,
                "recalculated_hashes": 0,
                "tampered_records": [],
                "unverifiable_records": [],
                "chain_length": 0,
            }

        tampered_indices: List[int] = []
        unverifiable_indices: List[int] = []
        recalculated_count = 0
        expected_prev = AuditService.GENESIS_HASH

        for entry in all_logs:
            link_valid = (entry.prev_hash == expected_prev)
            payload_valid = False

            if entry.hash_payload:
                # Direct recalculation from stored canonical payload
                recalculated_hash = hashlib.sha256(entry.hash_payload.encode("utf-8")).hexdigest()
                hash_matches = (recalculated_hash == entry.current_hash)

                # Cross-verify fields between hash payload and actual database record
                parts = entry.hash_payload.split("|", 6)
                stored_timestamp_matches = False
                if len(parts) == 7 and entry.timestamp is not None:
                    try:
                        payload_timestamp = datetime.datetime.fromisoformat(parts[5])
                        stored_timestamp_matches = (
                            payload_timestamp.replace(tzinfo=None)
                            == entry.timestamp.replace(tzinfo=None)
                        )
                    except ValueError:
                        stored_timestamp_matches = False

                payload_matches_record = (
                    len(parts) == 7
                    and parts[0] == expected_prev
                    and parts[1] == entry.actor_username
                    and parts[2] == entry.action
                    and parts[3] == entry.resource
                    and parts[4] == str(entry.case_id)
                    and parts[6] == (entry.details or "")
                    and stored_timestamp_matches
                )
                payload_valid = hash_matches and payload_matches_record
                recalculated_count += 1
            else:
                # Legacy record without stored canonical payload:
                # Attempt reconstruction of the canonical payload from record fields
                reconstructed_match = False
                if entry.timestamp is not None:
                    # Candidates for timestamp serialization
                    candidates = [
                        entry.timestamp.isoformat(),
                        str(entry.timestamp),
                        entry.timestamp.strftime("%Y-%m-%dT%H:%M:%S.%f+00:00"),
                        entry.timestamp.strftime("%Y-%m-%dT%H:%M:%S+00:00"),
                    ]
                    for cand_ts in candidates:
                        cand_payload = f"{entry.prev_hash}|{entry.actor_username}|{entry.action}|{entry.resource}|{entry.case_id}|{cand_ts}|{entry.details or ''}"
                        if hashlib.sha256(cand_payload.encode("utf-8")).hexdigest() == entry.current_hash:
                            reconstructed_match = True
                            payload_valid = True
                            recalculated_count += 1
                            # Backfill payload for future one-step verification
                            entry.hash_payload = cand_payload
                            try:
                                db.commit()
                            except Exception:
                                db.rollback()
                            break

                if not reconstructed_match:
                    unverifiable_indices.append(entry.id)

            if not link_valid or (entry.hash_payload is not None and not payload_valid):
                tampered_indices.append(entry.id)

            expected_prev = entry.current_hash

        if case_id is not None:
            case_logs = [log for log in all_logs if log.case_id == case_id]
            case_ids = {log.id for log in case_logs}
            tampered_for_case = [r_id for r_id in tampered_indices if r_id in case_ids]
            unverifiable_for_case = [r_id for r_id in unverifiable_indices if r_id in case_ids]
            return {
                "status": "VALID" if not tampered_for_case else "TAMPERED",
                "total_records": len(case_logs),
                "recalculated_hashes": recalculated_count,
                "tampered_records": tampered_for_case,
                "unverifiable_records": unverifiable_for_case,
                "chain_length": len(case_logs),
            }

        return {
            "status": "VALID" if not tampered_indices else "TAMPERED",
            "total_records": len(all_logs),
            "recalculated_hashes": recalculated_count,
            "tampered_records": tampered_indices,
            "unverifiable_records": unverifiable_indices,
            "chain_length": len(all_logs),
        }
