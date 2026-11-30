from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import AuditLog
from app.services.audit_service import AuditService


def make_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine)()


def test_audit_payload_tampering_is_detected():
    db = make_session()
    entry = AuditService.log_action(
        db, actor_username="tester", action="CREATE_CASE",
        resource="Case:TEST-1", case_id=1, details="Original details",
    )
    assert AuditService.verify_integrity(db)["status"] == "VALID"

    entry.details = "Changed details"
    db.commit()
    result = AuditService.verify_integrity(db)
    assert result["status"] == "TAMPERED"
    assert entry.id in result["tampered_records"]
    db.close()


def test_legacy_audit_rows_are_reported_as_unverifiable_not_tampered():
    db = make_session()
    legacy = AuditLog(
        actor_username="legacy", action="LOGIN_SUCCESS", resource="AUTH_SYSTEM",
        details="Legacy row", prev_hash=AuditService.GENESIS_HASH,
        current_hash="a" * 64, hash_payload=None,
    )
    db.add(legacy)
    db.commit()
    result = AuditService.verify_integrity(db)
    assert result["status"] == "VALID"
    assert legacy.id in result["unverifiable_records"]
    db.close()
