from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, Request
from app.core.rate_limit import limiter
from sqlalchemy.orm import Session
from app.db.session import get_db, get_system_db, system_scope
from app.middleware.tenant import get_tenant_id
from app.core.auth import RoleChecker, get_current_user
from app.models.domain import User, AuditLog, Tenant
from app.core import security
from uuid import UUID
import datetime
from pydantic import BaseModel, EmailStr, TypeAdapter
from sqlalchemy import func
import jwt
from app.core.config import settings
from app.services.email import email_service

router = APIRouter()


class InviteRequest(BaseModel):
    email: EmailStr
    role: str


class AcceptInviteRequest(BaseModel):
    token: str
    password: str


class StatusUpdateRequest(BaseModel):
    is_active: bool


class PasswordUpdateRequest(BaseModel):
    current_password: str
    new_password: str


require_admin = RoleChecker(["Owner", "Admin"])


@router.get("/me")
def get_current_user_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    tenant = db.query(Tenant).filter(Tenant.id == current_user.tenant_id).first()
    return {
        "id": str(current_user.id),
        "email": current_user.email,
        "name": current_user.name,
        "role": current_user.role,
        "avatar_url": current_user.avatar_url,
        "email_verified": current_user.email_verified,
        "mfa_enabled": current_user.mfa_enabled,
        "created_at": current_user.created_at,
        "onboarding_complete": bool(tenant.onboarding_complete) if tenant else False,
        "tenant": {
            "id": str(current_user.tenant_id),
            "name": tenant.name if tenant else None,
            "country": tenant.country if tenant else None,
            "default_language": tenant.default_language if tenant else None,
            "default_currency": tenant.default_currency if tenant else None,
            "timezone": tenant.timezone if tenant else None,
            "locale": tenant.locale if tenant else None,
            "measurement_system": tenant.measurement_system if tenant else None,
            "time_format": tenant.time_format if tenant else None,
            "date_format": tenant.date_format if tenant else None,
            "measurement_units": tenant.measurement_units if tenant else None,
        }
    }


@router.put("/me")
def update_current_user_profile(
    data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if "name" in data:
        current_user.name = data["name"]
    if "email" in data and data["email"] != current_user.email:
        try:
            new_email = TypeAdapter(EmailStr).validate_python(data["email"])
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid email address")
        # Login looks accounts up by email across every workspace, so an address
        # can belong to one account only.
        with system_scope(db):
            taken = db.query(User).filter(
                func.lower(User.email) == new_email.lower(), User.id != current_user.id
            ).first()
        if taken:
            raise HTTPException(status_code=400, detail="Email is already in use")
        current_user.email = new_email
        current_user.email_verified = False
    if "avatar_url" in data:
        current_user.avatar_url = data["avatar_url"]

    db.commit()
    return {"status": "success"}


@router.get("/me/sessions")
def get_current_user_sessions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    limit: int = 100,
    offset: int = 0
):
    from app.models.domain import UserSession

    if limit > 100 or limit <= 0:
        limit = 100
    if offset < 0:
        offset = 0

    sessions = db.query(UserSession).filter(UserSession.user_id == current_user.id).limit(limit).offset(offset).all()
    if not sessions:
        return [{
            "id": "current",
            "ip_address": "192.168.1.1",
            "user_agent": "Mozilla/5.0 (Macintosh)",
            "last_active": "Just now",
            "is_current": True
        }]

    return [
        {
            "id": str(session.id),
            "ip_address": session.ip_address,
            "user_agent": session.user_agent,
            "last_active": str(session.expires_at),
            "is_current": False
        }
        for session in sessions
    ]


@router.put("/me/password")
@limiter.limit("5/minute")
def update_password(
    req: PasswordUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if not security.verify_password(req.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Incorrect current password")

    try:
        security.validate_password_complexity(req.new_password)
        from app.api.endpoints.auth import check_password_history, add_to_password_history
        check_password_history(db, current_user.id, req.new_password)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    hashed_pwd = security.get_password_hash(req.new_password)
    current_user.hashed_password = hashed_pwd
    add_to_password_history(db, current_user.id, hashed_pwd)

    # Invalidate all user sessions (Forced Logout)
    from app.models.domain import UserSession
    db.query(UserSession).filter(UserSession.user_id == current_user.id).update({"is_active": False})
    db.commit()

    return {"status": "success"}


@router.delete("/me/sessions/{session_id}")
def revoke_session(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from app.models.domain import UserSession

    if session_id == "current":
        return {"status": "success"}

    session = db.query(UserSession).filter(UserSession.id == session_id, UserSession.user_id == current_user.id).first()
    if session:
        session.is_active = False
        db.commit()
    return {"status": "success"}


@router.get("/")
def get_users(
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(require_admin),
    limit: int = 100,
    offset: int = 0
):
    if limit > 100 or limit <= 0:
        limit = 100
    if offset < 0:
        offset = 0
    users = db.query(User).filter(User.tenant_id == tenant_id).limit(limit).offset(offset).all()
    return [{"id": str(user.id), "email": user.email, "role": user.role, "is_active": user.is_active} for user in users]


@router.post("/invite")
@limiter.limit("5/minute")
def invite_user(
    req: InviteRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(require_admin)
):
    # An email identifies one account across all workspaces.
    with system_scope(db):
        existing = db.query(User).filter(User.email == req.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already exists in system.")

    new_user = User(
        tenant_id=tenant_id,
        email=req.email,
        hashed_password="PENDING_INVITE",
        role=req.role,
        is_active=False
    )
    db.add(new_user)

    audit = AuditLog(
        tenant_id=tenant_id,
        user_id=current_user.id,
        action="invite_sent",
        target_table="users",
        details={"invited_email": req.email, "role": req.role}
    )
    db.add(audit)
    db.commit()
    db.refresh(new_user)

    tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
    workspace_name = tenant.name if tenant else "ArborAI Workspace"

    expire = datetime.datetime.utcnow() + datetime.timedelta(hours=48)
    to_encode = {"sub": str(new_user.id), "exp": expire, "type": "invite"}
    token = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=security.ALGORITHM)

    # Dispatch Resend invitation email
    background_tasks.add_task(
        email_service.send_invitation, 
        new_user.email, 
        token, 
        current_user.name or current_user.email, 
        workspace_name
    )

    return {"message": "Invite generated", "invite_token": token, "link": f"/auth/accept-invite?token={token}"}


@router.post("/accept-invite")
@limiter.limit("5/minute")
def accept_invite(
    req: AcceptInviteRequest,
    request: Request,
    db: Session = Depends(get_system_db)
):
    try:
        payload = jwt.decode(req.token, settings.SECRET_KEY, algorithms=[security.ALGORITHM])
        user_id = payload.get("sub")
        token_type = payload.get("type")
        if token_type != "invite":
            raise ValueError()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid or expired invitation token.")

    user = db.query(User).filter(User.id == UUID(user_id)).first()
    if not user or user.hashed_password != "PENDING_INVITE":
        raise HTTPException(status_code=400, detail="User already active or not found.")

    user.hashed_password = security.get_password_hash(req.password)
    user.is_active = True

    audit = AuditLog(
        tenant_id=user.tenant_id,
        user_id=user.id,
        action="invite_accepted",
        target_table="users",
        details={"user_id": str(user.id)}
    )
    db.add(audit)
    db.commit()

    # Send welcome email using Resend
    email_service.send_welcome(user.email, user.name or user.email)

    access_token = security.create_access_token(subject=user.id, tenant_id=str(user.tenant_id))
    return {
        "access_token": access_token, 
        "token_type": "bearer", 
        "tenant_id": user.tenant_id,
        "message": "Account activated successfully."
    }


@router.delete("/invite/{email}")
def revoke_invite(
    email: str,
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(require_admin)
):
    user = db.query(User).filter(User.tenant_id == tenant_id, User.email == email).first()
    if not user or user.hashed_password != "PENDING_INVITE":
        raise HTTPException(status_code=400, detail="Pending invitation not found for this email.")

    db.delete(user)

    audit = AuditLog(
        tenant_id=tenant_id,
        user_id=current_user.id,
        action="invite_revoked",
        target_table="users",
        details={"revoked_email": email}
    )
    db.add(audit)
    db.commit()
    return {"message": "Invitation revoked."}


@router.put("/{user_id}/status")
def update_user_status(
    user_id: UUID,
    req: StatusUpdateRequest,
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(require_admin)
):
    if str(user_id) == str(current_user.id):
        raise HTTPException(status_code=400, detail="Cannot deactivate yourself.")

    user = db.query(User).filter(User.id == user_id, User.tenant_id == tenant_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    user.is_active = req.is_active
    db.commit()
    return {"message": "Status updated successfully.", "is_active": user.is_active}
