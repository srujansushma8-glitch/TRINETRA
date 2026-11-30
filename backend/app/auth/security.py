import datetime
import hashlib
import hmac
import re
import uuid
from typing import Optional, Set

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
import jwt
from jwt import InvalidTokenError
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import User, RevokedToken
from app.schemas import TokenData

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR}/auth/login")
_password_hasher = PasswordHasher()
_LEGACY_SALT = os_salt = getattr(settings, "LEGACY_SALT", "trinetra_karnataka_police_salt_2026")

# In-memory revocation cache for high-speed sub-millisecond lookup
_REVOKED_JTI_CACHE: Set[str] = set()

# Canonical 4-Tier RBAC Roles
ROLE_ADMINISTRATOR = "Administrator"
ROLE_SENIOR_INVESTIGATOR = "Senior Investigator"
ROLE_INVESTIGATOR = "Investigator"
ROLE_READONLY_AUDITOR = "Read-only Auditor"

VALID_ROLES = {
    ROLE_ADMINISTRATOR,
    ROLE_SENIOR_INVESTIGATOR,
    ROLE_INVESTIGATOR,
    ROLE_READONLY_AUDITOR,
}

ROLE_ALIASES = {
    "Admin": ROLE_ADMINISTRATOR,
    "Supervisor": ROLE_SENIOR_INVESTIGATOR,
    "Auditor": ROLE_READONLY_AUDITOR,
}


def normalize_role(role: str) -> str:
    return ROLE_ALIASES.get(role, role)


def validate_password_strength(password: str) -> None:
    """Enforce NIST SP 800-63B compliant password strength standards."""
    if not password or len(password) < 10:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 10 characters long.",
        )
    if not re.search(r"[A-Z]", password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must contain at least one uppercase letter (A-Z).",
        )
    if not re.search(r"[a-z]", password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must contain at least one lowercase letter (a-z).",
        )
    if not re.search(r"\d", password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must contain at least one digit (0-9).",
        )
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>_\-+=]", password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must contain at least one special character (!@#$%^&*...).",
        )


def get_password_hash(password: str) -> str:
    """Hash a password using Argon2id with a unique random salt."""
    return _password_hasher.hash(password)


def hash_password(password: str) -> str:
    """Backward-compatible alias used by older project code."""
    return get_password_hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify Argon2 hashes and legacy SHA-256 hashes during migration."""
    if not hashed_password:
        return False
    if hashed_password.startswith("$argon2"):
        try:
            return _password_hasher.verify(hashed_password, plain_password)
        except (VerifyMismatchError, VerificationError, InvalidHashError):
            return False

    # Existing demo databases contain hashes made by the old fixed-salt SHA-256 code.
    legacy = hashlib.sha256((_LEGACY_SALT + plain_password).encode("utf-8")).hexdigest()
    return hmac.compare_digest(legacy, hashed_password)


def needs_password_rehash(hashed_password: str) -> bool:
    return not hashed_password.startswith("$argon2")


def create_access_token(data: dict, expires_delta: Optional[datetime.timedelta] = None) -> str:
    to_encode = data.copy()
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    expire = now_utc + (expires_delta or datetime.timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    jti = str(uuid.uuid4())
    to_encode.update({"exp": expire, "jti": jti, "iat": now_utc})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def revoke_token(token: str, db: Session) -> bool:
    """Invalidates an active JWT session immediately by recording its JTI."""
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
            options={"verify_exp": False},
        )
        jti = payload.get("jti")
        sub = payload.get("sub", "unknown")
        exp = payload.get("exp")
        if not jti:
            return False
        _REVOKED_JTI_CACHE.add(jti)
        if exp:
            expires_at = datetime.datetime.fromtimestamp(exp, tz=datetime.timezone.utc).replace(tzinfo=None)
        else:
            expires_at = datetime.datetime.utcnow() + datetime.timedelta(hours=24)

        revoked = RevokedToken(jti=jti, username=sub, expires_at=expires_at)
        db.add(revoked)
        db.commit()
        return True
    except Exception:
        return False


def is_token_revoked(jti: str, db: Session) -> bool:
    if not jti:
        return False
    if jti in _REVOKED_JTI_CACHE:
        return True
    revoked = db.query(RevokedToken).filter(RevokedToken.jti == jti).first()
    if revoked:
        _REVOKED_JTI_CACHE.add(jti)
        return True
    return False


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        username = payload.get("sub")
        jti = payload.get("jti")
        if not username:
            raise credentials_exception
        if jti and is_token_revoked(jti, db):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session has been terminated or revoked. Please log in again.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        token_data = TokenData(username=username, role=payload.get("role"))
    except (InvalidTokenError, ValueError):
        raise credentials_exception

    user = db.query(User).filter(User.username == token_data.username).first()
    if user is None or not user.is_active:
        raise credentials_exception
    return user


def require_role(allowed_roles: list[str]):
    canonical_allowed = {normalize_role(r) for r in allowed_roles}
    for r in list(canonical_allowed):
        if r == ROLE_ADMINISTRATOR:
            canonical_allowed.add("Admin")
        elif r == ROLE_SENIOR_INVESTIGATOR:
            canonical_allowed.add("Supervisor")
        elif r == ROLE_READONLY_AUDITOR:
            canonical_allowed.add("Auditor")

    def role_checker(current_user: User = Depends(get_current_user)) -> User:
        user_role_norm = normalize_role(current_user.role)
        if user_role_norm not in canonical_allowed and current_user.role not in canonical_allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required role: {', '.join(allowed_roles)}. Your role is '{current_user.role}'.",
            )
        return current_user
    return role_checker


def require_mutation_allowed(current_user: User = Depends(get_current_user)) -> User:
    """Blocks Read-only Auditor accounts from modifying or creating investigation data."""
    if normalize_role(current_user.role) == ROLE_READONLY_AUDITOR:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Read-only Auditor accounts are restricted from modifying or creating investigation data.",
        )
    return current_user
