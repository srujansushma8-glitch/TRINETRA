from datetime import datetime, timezone, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Header
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from app.config import settings
from app.database import get_db
from app.models import User
from app.schemas import (
    UserCreate, UserResponse, Token, PasswordChangeRequest,
    PasswordResetRequest, UserStatusUpdateRequest
)
from app.auth.security import (
    verify_password, get_password_hash, create_access_token, get_current_user,
    require_role, needs_password_rehash, validate_password_strength,
    revoke_token, oauth2_scheme, normalize_role, VALID_ROLES
)
from app.services.audit_service import AuditService

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", response_model=UserResponse)
def register_user(
    user_in: UserCreate,
    db: Session = Depends(get_db)
):
    """
    Investigator account registration.
    In production (ENABLE_PUBLIC_REGISTRATION=false), unauthenticated public registration is blocked.
    """
    if not settings.ENABLE_PUBLIC_REGISTRATION:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Public investigator registration is disabled in production. Accounts must be provisioned by an authorized Administrator."
        )

    validate_password_strength(user_in.password)

    existing = db.query(User).filter((User.username == user_in.username) | (User.email == user_in.email)).first()
    if existing:
        raise HTTPException(status_code=400, detail="Username or Email already registered.")
        
    new_user = User(
        username=user_in.username,
        email=user_in.email,
        hashed_password=get_password_hash(user_in.password),
        full_name=user_in.full_name,
        badge_number=user_in.badge_number,
        # Self-registration must never grant elevated privileges
        role="Investigator",
        is_active=True
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    AuditService.log_action(
        db=db,
        actor_username="SYSTEM",
        action="USER_REGISTRATION",
        resource=f"User:{new_user.username}",
        user_id=new_user.id,
        details=f"Registered investigator account for {new_user.username} (Role: {new_user.role})"
    )
    return new_user

@router.post("/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == form_data.username).first()
    now_utc = datetime.now(timezone.utc)
    
    # Check if account is locked due to too many failed attempts
    if user and user.locked_until:
        locked_until_utc = user.locked_until
        if locked_until_utc.tzinfo is None:
            locked_until_utc = locked_until_utc.replace(tzinfo=timezone.utc)
        if locked_until_utc > now_utc:
            remaining = int((locked_until_utc - now_utc).total_seconds() / 60) + 1
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Account is temporarily locked due to excessive failed attempts. Please retry in {remaining} minute(s)."
            )

    if not user or not verify_password(form_data.password, user.hashed_password):
        if user:
            user.failed_login_attempts = (user.failed_login_attempts or 0) + 1
            if user.failed_login_attempts >= 5:
                user.locked_until = now_utc + timedelta(minutes=15)
                db.commit()
                AuditService.log_action(
                    db=db,
                    actor_username=user.username,
                    action="ACCOUNT_LOCKED",
                    resource="AUTH_SYSTEM",
                    user_id=user.id,
                    details="Account temporarily locked for 15 minutes after 5 consecutive failed login attempts."
                )
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Account locked for 15 minutes due to 5 consecutive failed login attempts."
                )
            db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive or suspended investigator account. Contact an administrator."
        )

    # Reset failed attempts counter on successful authentication
    user.failed_login_attempts = 0
    user.locked_until = None

    # Transparently upgrade old legacy hashes to Argon2id upon successful authentication
    if needs_password_rehash(user.hashed_password):
        user.hashed_password = get_password_hash(form_data.password)

    db.commit()

    access_token = create_access_token(data={"sub": user.username, "role": user.role})
    
    AuditService.log_action(
        db=db,
        actor_username=user.username,
        action="LOGIN_SUCCESS",
        resource="AUTH_SYSTEM",
        user_id=user.id,
        details="User successfully authenticated."
    )
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user
    }

@router.post("/logout")
def logout(
    token: str = Depends(oauth2_scheme),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Terminates the current investigator session and invalidates the token server-side.
    """
    success = revoke_token(token, db)
    AuditService.log_action(
        db=db,
        actor_username=current_user.username,
        action="LOGOUT_SUCCESS",
        resource="AUTH_SYSTEM",
        user_id=current_user.id,
        details="User signed out. Session token permanently revoked."
    )
    return {"message": "Session terminated successfully.", "revoked": success}

@router.get("/me", response_model=UserResponse)
def get_current_user_profile(current_user: User = Depends(get_current_user)):
    return current_user

@router.post("/change-password")
def change_password(
    req: PasswordChangeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Allow an authenticated user to change their own password."""
    if not verify_password(req.old_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password does not match.")
    
    validate_password_strength(req.new_password)

    current_user.hashed_password = get_password_hash(req.new_password)
    db.commit()

    AuditService.log_action(
        db=db,
        actor_username=current_user.username,
        action="CHANGE_PASSWORD",
        resource=f"User:{current_user.username}",
        user_id=current_user.id,
        details="User successfully updated their account password."
    )
    return {"message": "Password updated successfully."}

@router.get("/users", response_model=List[UserResponse])
def list_system_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["Senior Investigator", "Supervisor", "Administrator", "Admin", "Read-only Auditor", "Auditor"]))
):
    """List all accounts for user management (Supervisors, Admins, and Auditors)."""
    return db.query(User).order_by(User.id.asc()).all()

@router.post("/users", response_model=UserResponse)
def admin_create_user(
    user_in: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["Administrator", "Admin"]))
):
    """Admin-only account provisioning across the 4-tier RBAC system."""
    validate_password_strength(user_in.password)

    existing = db.query(User).filter((User.username == user_in.username) | (User.email == user_in.email)).first()
    if existing:
        raise HTTPException(status_code=400, detail="Username or Email already registered.")

    allowed_roles = {
        "Investigator", "Senior Investigator", "Supervisor",
        "Administrator", "Admin", "Read-only Auditor", "Auditor"
    }
    role = user_in.role if user_in.role in allowed_roles else "Investigator"

    new_user = User(
        username=user_in.username,
        email=user_in.email,
        hashed_password=get_password_hash(user_in.password),
        full_name=user_in.full_name,
        badge_number=user_in.badge_number,
        role=role,
        is_active=True
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    AuditService.log_action(
        db=db,
        actor_username=current_user.username,
        action="ADMIN_CREATE_USER",
        resource=f"User:{new_user.username}",
        user_id=new_user.id,
        details=f"Admin created user with role {new_user.role} and badge {new_user.badge_number}"
    )
    return new_user

@router.put("/users/{user_id}/status")
def admin_update_user_status(
    user_id: int,
    req: UserStatusUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["Administrator", "Admin"]))
):
    """Admin-only account activation / deactivation (instant session revocation)."""
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    if target.id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot deactivate your own administrator account.")

    target.is_active = req.is_active
    db.commit()

    action_label = "ACTIVATED" if req.is_active else "DEACTIVATED"
    AuditService.log_action(
        db=db,
        actor_username=current_user.username,
        action=f"ADMIN_{action_label}_USER",
        resource=f"User:{target.username}",
        user_id=target.id,
        details=f"Account status set to {'Active' if req.is_active else 'Inactive'}."
    )
    return {"message": f"User account has been {action_label.lower()}."}

@router.post("/users/{user_id}/reset-password")
def admin_reset_password(
    user_id: int,
    req: PasswordResetRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["Administrator", "Admin"]))
):
    """Admin-only password reset for a user with strength validation."""
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    
    validate_password_strength(req.new_password)

    target.hashed_password = get_password_hash(req.new_password)
    target.failed_login_attempts = 0
    target.locked_until = None
    db.commit()

    AuditService.log_action(
        db=db,
        actor_username=current_user.username,
        action="ADMIN_RESET_PASSWORD",
        resource=f"User:{target.username}",
        user_id=target.id,
        details=f"Administrator reset password for user {target.username}."
    )
    return {"message": f"Password reset successfully for user {target.username}."}
