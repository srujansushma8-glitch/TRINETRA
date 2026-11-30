import hashlib
import hmac

from app.auth.security import get_password_hash, verify_password, needs_password_rehash


def test_argon2_password_hash_is_salted_and_verifiable():
    first = get_password_hash("CorrectHorseBatteryStaple1!")
    second = get_password_hash("CorrectHorseBatteryStaple1!")
    assert first.startswith("$argon2")
    assert first != second
    assert verify_password("CorrectHorseBatteryStaple1!", first)
    assert not verify_password("wrong-password", first)
    assert not needs_password_rehash(first)


def test_legacy_password_hash_can_be_verified_for_migration():
    password = "investigator123"
    salt = "trinetra_karnataka_police_salt_2026"
    legacy = hashlib.sha256((salt + password).encode("utf-8")).hexdigest()
    assert verify_password(password, legacy)
    assert not verify_password("incorrect", legacy)
    assert needs_password_rehash(legacy)
