from fastapi import APIRouter, Depends, HTTPException, status, Request, BackgroundTasks, Response
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta
import datetime
import uuid
import jwt
import pyotp
import qrcode
import base64
from io import BytesIO
from typing import Optional, List
import secrets

from app.db.session import get_db, get_system_db
from app.models.domain import User, Tenant, AuthToken, BackupCode, UserSession, AuditLog, PasswordHistory
from app.core import security
from app.core.config import settings
from app.core.regional import COUNTRY_DEFAULTS, get_country_defaults
from app.schemas.domain import (
    Token, RegisterRequest, ForgotPasswordRequest, ResetPasswordRequest, 
    VerifyEmailRequest, MFAVerifyRequest, MFASetupResponse, MFAVerifyResponse, MFALoginRequest
)
from app.core.auth import get_current_user
from uuid import UUID
from app.core.rate_limit import limiter
from app.services.email import email_service

router = APIRouter()

import re
import random
import string

RESERVED_SUBDOMAINS = {
    "admin", "api", "billing", "www", "app", "support", "status", "mail",
    "dev", "staging", "auth", "login", "register", "system", "dashboard",
    "account", "accounts", "help", "cdn", "static", "assets", "public"
}

def generate_subdomain(business_name: str, db: Session) -> str:
    base_slug = re.sub(r'[^a-z0-9]+', '-', business_name.lower()).strip('-')
    if not base_slug or base_slug in RESERVED_SUBDOMAINS:
        base_slug = f"{base_slug}-co" if base_slug else "workspace"
        
    candidates = [
        base_slug,
        f"{base_slug}-2",
        f"{base_slug}-tree",
        f"{base_slug}-us"
    ]
    
    for candidate in candidates:
        if candidate in RESERVED_SUBDOMAINS:
            continue
        existing = db.query(Tenant).filter(Tenant.subdomain == candidate).first()
        if not existing:
            return candidate
            
    while True:
        random_suffix = ''.join(random.choices(string.ascii_lowercase + string.digits, k=4))
        candidate = f"{base_slug}-{random_suffix}"
        if candidate in RESERVED_SUBDOMAINS:
            continue
        existing = db.query(Tenant).filter(Tenant.subdomain == candidate).first()
        if not existing:
            return candidate

def log_security_event(
    db: Session,
    tenant_id: Optional[UUID],
    user_id: Optional[UUID],
    action: str,
    target_table: str,
    details: dict,
    request: Request
):
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    correlation_id = request.headers.get("x-correlation-id") or str(uuid.uuid4())
    
    if not tenant_id:
        host = request.headers.get("host", "")
        parts = host.split(".")
        if len(parts) > 2:
            subdomain = parts[0]
            tenant = db.query(Tenant).filter(Tenant.subdomain == subdomain).first()
            if tenant:
                tenant_id = tenant.id
        if not tenant_id:
            tenant = db.query(Tenant).first()
            if tenant:
                tenant_id = tenant.id
                
    if tenant_id:
        audit_details = {
            **details,
            "ip": ip_address,
            "user_agent": user_agent,
            "correlation_id": correlation_id,
            "timestamp": datetime.datetime.utcnow().isoformat()
        }
        
        audit_log = AuditLog(
            tenant_id=tenant_id,
            user_id=user_id,
            action=action,
            target_table=target_table,
            details=audit_details
        )
        db.add(audit_log)
        db.commit()

def check_password_history(db: Session, user_id: UUID, new_password: str) -> None:
    history = db.query(PasswordHistory).filter(PasswordHistory.user_id == user_id).order_by(PasswordHistory.created_at.desc()).limit(3).all()
    for hist in history:
        if security.verify_password(new_password, hist.hashed_password):
            raise ValueError("Password matches one of your last 3 passwords. Please choose a new password.")

def add_to_password_history(db: Session, user_id: UUID, hashed_password: str) -> None:
    hist = PasswordHistory(user_id=user_id, hashed_password=hashed_password)
    db.add(hist)
    db.commit()

def issue_mfa_challenge(db: Session, user: User, request: Request) -> dict:
    """Return the response that sends an MFA-enabled user to the code step.

    The token it carries is only valid at /login/mfa; it is not an access token.
    """
    expire = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=5)
    mfa_token = jwt.encode(
        {"sub": str(user.id), "type": "mfa_challenge", "exp": expire, "tenant_id": str(user.tenant_id)},
        settings.SECRET_KEY,
        algorithm=security.ALGORITHM,
    )
    log_security_event(db, user.tenant_id, user.id, "MFA_CHALLENGE_PRESENTED", "users", {}, request)
    return {
        "status": "mfa_required",
        "mfa_token": mfa_token,
        "access_token": "",
        "token_type": "bearer",
        "tenant_id": user.tenant_id,
    }


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")
def register_tenant(
    req: RegisterRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_system_db)
):
    import logging
    logger = logging.getLogger("arborai.auth")
    correlation_id = request.headers.get("x-correlation-id") or str(uuid.uuid4())
    
    logger.info(
        f"[REGISTRATION_STARTED] Correlation-ID: {correlation_id} | "
        f"Email: {req.business_email} | Business: {req.business_name} | "
        f"Country: {req.country} | IP: {request.client.host if request.client else 'unknown'}"
    )

    if req.country not in COUNTRY_DEFAULTS:
        logger.warning(f"[REGISTRATION_FAILED] Unsupported country: {req.country} | Correlation-ID: {correlation_id}")
        raise HTTPException(status_code=400, detail="Unsupported country")

    try:
        security.validate_password_complexity(req.password)
    except ValueError as e:
        logger.warning(f"[REGISTRATION_FAILED] Password validation failed: {str(e)} | Correlation-ID: {correlation_id}")
        raise HTTPException(status_code=400, detail=str(e))

    # Check if email exists
    existing_user = db.query(User).filter(User.email == req.business_email).first()
    if existing_user:
        logger.warning(f"[REGISTRATION_FAILED] Email already exists: {req.business_email} | Correlation-ID: {correlation_id}")
        raise HTTPException(status_code=400, detail="Email already registered")

    subdomain = generate_subdomain(req.business_name, db)
    defaults = get_country_defaults(req.country)

    # Create Tenant
    new_tenant = Tenant(
        name=req.business_name,
        subdomain=subdomain,
        status="active",
        email=req.business_email,
        country=req.country,
        business_region=req.country,
        default_currency=defaults["default_currency"],
        default_language=defaults["default_language"],
        timezone=defaults["timezone"],
        date_format=defaults["date_format"],
        number_format=defaults["number_format"],
        onboarding_complete=False,
    )
    db.add(new_tenant)
    db.commit()
    db.refresh(new_tenant)

    # Create Owner User (inactive until verified)
    hashed_password = security.get_password_hash(req.password)
    new_user = User(
        tenant_id=new_tenant.id,
        email=req.business_email,
        hashed_password=hashed_password,
        role="Owner",
        is_active=False,
        name=req.owner_name,
        email_verified=False,
        failed_login_attempts=0
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    add_to_password_history(db, new_user.id, hashed_password)
    
    logger.info(
        f"[USER_CREATED] Correlation-ID: {correlation_id} | "
        f"Tenant-ID: {new_tenant.id} | User-ID: {new_user.id} | Email: {new_user.email}"
    )

    # Create email verification token
    token_str = str(uuid.uuid4())
    auth_token = AuthToken(
        user_id=new_user.id,
        token=token_str,
        token_type='email_verification',
        expires_at=datetime.datetime.utcnow() + datetime.timedelta(days=7)
    )
    db.add(auth_token)
    db.commit()
    
    logger.info(
        f"[VERIFICATION_TOKEN_CREATED] Correlation-ID: {correlation_id} | "
        f"User-ID: {new_user.id} | Token: {token_str}"
    )

    # Send verification email synchronously
    try:
        email_service.send_verification(new_user.email, token_str, correlation_id=correlation_id)
    except Exception as e:
        logger.error(
            f"[REGISTRATION_EMAIL_FAILED] Correlation-ID: {correlation_id} | "
            f"Failed to send verification email: {str(e)}"
        )
        try:
            # Delete auth token first
            db.delete(auth_token)
            db.commit()
            
            # Delete password history
            db.query(PasswordHistory).filter(PasswordHistory.user_id == new_user.id).delete()
            db.commit()
            
            # Delete user
            db.delete(new_user)
            db.commit()
            
            # Delete tenant
            db.delete(new_tenant)
            db.commit()
        except Exception as rollback_err:
            logger.error(f"[REGISTRATION_ROLLBACK_FAILED] Correlation-ID: {correlation_id} | {str(rollback_err)}")
            db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to deliver verification email: {str(e)}"
        )

    # Send welcome and workspace created emails as background tasks
    logger.info(f"[BACKGROUND_TASK_STARTED] Correlation-ID: {correlation_id} | Enqueuing welcome & workspace creation emails")
    background_tasks.add_task(email_service.send_welcome, new_user.email, new_user.name or new_user.email, correlation_id)
    background_tasks.add_task(email_service.send_workspace_created, new_user.email, new_tenant.name, correlation_id)

    log_security_event(db, new_tenant.id, new_user.id, "REGISTRATION", "users", {}, request)

    return {"access_token": "", "token_type": "bearer", "tenant_id": new_tenant.id}

@router.post("/login", response_model=Token)
@limiter.limit("10/minute")
def login_for_access_token(
    response: Response,
    request: Request,
    db: Session = Depends(get_system_db),
    form_data: OAuth2PasswordRequestForm = Depends()
):
    user = db.query(User).filter(User.email == form_data.username).first()
    now = datetime.datetime.now(datetime.timezone.utc)
    
    if user:
        if user.locked_until and user.locked_until > now:
            lock_duration = int((user.locked_until - now).total_seconds())
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Account is temporarily locked. Try again in {lock_duration} seconds.",
            )
            
        if user.locked_until and user.locked_until <= now:
            user.failed_login_attempts = 0
            user.locked_until = None
            db.commit()

    if not user or not security.verify_password(form_data.password, user.hashed_password):
        if user:
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= 5:
                user.locked_until = now + datetime.timedelta(minutes=15)
                db.commit()
                log_security_event(db, user.tenant_id, user.id, "LOCKOUT", "users", {"reason": "5 failed login attempts"}, request)
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Account is locked for 15 minutes due to multiple failed login attempts.",
                )
            db.commit()
            log_security_event(db, user.tenant_id, user.id, "LOGIN_FAILED", "users", {"attempts": user.failed_login_attempts}, request)
        else:
            log_security_event(db, None, None, "LOGIN_FAILED", "users", {"email": form_data.username}, request)
            
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is not active. Please check your email to verify your address.",
        )
        
    if user.mfa_enabled:
        # The failure counter is shared with the MFA step and is cleared only once
        # the code is accepted. Clearing it here would let someone who knows the
        # password reset it between guesses and try codes without ever locking out.
        return issue_mfa_challenge(db, user, request)

    user.failed_login_attempts = 0
    user.locked_until = None
    db.commit()
        
    # Create session
    refresh_token = secrets.token_hex(32)
    session_expires = now + datetime.timedelta(days=7)
    
    session = UserSession(
        user_id=user.id,
        token=refresh_token,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
        expires_at=session_expires,
        is_active=True
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    
    access_token = security.create_access_token(
        subject=user.id,
        session_id=str(session.id),
        tenant_id=str(user.tenant_id)
    )
    
    log_security_event(db, user.tenant_id, user.id, "LOGIN_SUCCESS", "users", {"session_id": str(session.id)}, request)
    
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=15 * 60,
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=7 * 24 * 3600,
    )
    
    return {"access_token": access_token, "token_type": "bearer", "tenant_id": user.tenant_id}

@router.post("/login/mfa", response_model=Token)
@limiter.limit("5/minute")
def verify_mfa_login(
    req: MFALoginRequest,
    response: Response,
    request: Request,
    db: Session = Depends(get_system_db)
):
    import jwt
    try:
        payload = jwt.decode(req.mfa_token, settings.SECRET_KEY, algorithms=[security.ALGORITHM])
        user_id = payload.get("sub")
        token_type = payload.get("type")
        if token_type != "mfa_challenge":
            raise ValueError("Invalid token type")
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid or expired MFA token.")
        
    user = db.query(User).filter(User.id == UUID(user_id)).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=400, detail="User not found or inactive.")
        
    # Check account lockout before verifying code
    now = datetime.datetime.now(datetime.timezone.utc)
    if user.locked_until and user.locked_until > now:
        lock_duration = int((user.locked_until - now).total_seconds())
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Account is temporarily locked. Try again in {lock_duration} seconds.",
        )
        
    if user.locked_until and user.locked_until <= now:
        user.failed_login_attempts = 0
        user.locked_until = None
        db.commit()

    # Verify TOTP code or backup code
    mfa_verified = False
    totp = pyotp.TOTP(user.mfa_secret)
    if totp.verify(req.code):
        mfa_verified = True
    else:
        # Check backup codes
        backup_codes = db.query(BackupCode).filter(BackupCode.user_id == user.id, BackupCode.used == False).all()
        for bc in backup_codes:
            if security.verify_password(req.code, bc.code_hash):
                bc.used = True
                mfa_verified = True
                break

    if not mfa_verified:
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= 5:
            user.locked_until = now + datetime.timedelta(minutes=15)
            db.commit()
            log_security_event(db, user.tenant_id, user.id, "LOCKOUT", "users", {"reason": "5 failed MFA attempts"}, request)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Account is locked for 15 minutes due to multiple failed verification attempts.",
            )
        db.commit()
        log_security_event(db, user.tenant_id, user.id, "MFA_LOGIN_FAILED", "users", {"attempts": user.failed_login_attempts}, request)
        raise HTTPException(status_code=400, detail="Invalid verification code")
        
    user.failed_login_attempts = 0
    user.locked_until = None
    db.commit()

    # Create session
    refresh_token = secrets.token_hex(32)
    session_expires = now + datetime.timedelta(days=7)
    
    session = UserSession(
        user_id=user.id,
        token=refresh_token,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
        expires_at=session_expires,
        is_active=True
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    
    access_token = security.create_access_token(
        subject=user.id,
        session_id=str(session.id),
        tenant_id=str(user.tenant_id)
    )
    
    log_security_event(db, user.tenant_id, user.id, "LOGIN_SUCCESS", "users", {"session_id": str(session.id), "mfa": True}, request)
    
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=15 * 60,
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=7 * 24 * 3600,
    )
    
    return {"access_token": access_token, "token_type": "bearer", "tenant_id": user.tenant_id}

@router.post("/refresh", response_model=Token)
@limiter.limit("120/minute")
def refresh_token(
    response: Response,
    request: Request,
    db: Session = Depends(get_system_db)
):
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token missing",
        )
        
    session = db.query(UserSession).filter(UserSession.token == refresh_token).first()
    
    if session and not session.is_active:
        db.query(UserSession).filter(UserSession.user_id == session.user_id).update({"is_active": False})
        db.commit()
        log_security_event(db, None, session.user_id, "REFRESH_REUSE_REVOCATION", "user_sessions", {"token": refresh_token}, request)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token reuse detected. All sessions revoked.",
        )
        
    now = datetime.datetime.now(datetime.timezone.utc)
    if not session or session.expires_at < now:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired or invalid",
        )
        
    user = db.query(User).filter(User.id == session.user_id).first()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )
        
    session.is_active = False
    db.commit()
    
    new_refresh_token = secrets.token_hex(32)
    new_session = UserSession(
        user_id=user.id,
        token=new_refresh_token,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
        expires_at=now + datetime.timedelta(days=7),
        is_active=True
    )
    db.add(new_session)
    db.commit()
    db.refresh(new_session)
    
    new_access_token = security.create_access_token(
        subject=user.id,
        session_id=str(new_session.id),
        tenant_id=str(user.tenant_id)
    )
    
    log_security_event(db, user.tenant_id, user.id, "TOKEN_REFRESH", "user_sessions", {"old_session_id": str(session.id), "new_session_id": str(new_session.id)}, request)
    
    response.set_cookie(
        key="access_token",
        value=new_access_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=15 * 60,
    )
    response.set_cookie(
        key="refresh_token",
        value=new_refresh_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=7 * 24 * 3600,
    )
    
    return {"access_token": new_access_token, "token_type": "bearer", "tenant_id": user.tenant_id}

@router.post("/logout")
def logout(
    response: Response,
    request: Request,
    db: Session = Depends(get_system_db)
):
    access_token = request.cookies.get("access_token")
    if not access_token:
        # Mobile clients send the access token as a Bearer header.
        auth_header = request.headers.get("authorization", "")
        if auth_header.startswith("Bearer "):
            access_token = auth_header.split(" ", 1)[1]
    session_id = None
    if access_token:
        try:
            payload = security.decode_access_token(access_token)
            session_id = payload.get("session_id")
        except Exception:
            pass
            
    if session_id:
        session = db.query(UserSession).filter(UserSession.id == UUID(session_id)).first()
        if session:
            session.is_active = False
            db.commit()
            log_security_event(db, None, session.user_id, "LOGOUT", "user_sessions", {"session_id": session_id}, request)
            
    response.delete_cookie(key="access_token")
    response.delete_cookie(key="refresh_token")
    return {"status": "success", "message": "Logged out successfully"}

@router.post("/logout-everywhere")
def logout_everywhere(
    response: Response,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    db.query(UserSession).filter(UserSession.user_id == current_user.id).update({"is_active": False})
    db.commit()
    log_security_event(db, current_user.tenant_id, current_user.id, "LOGOUT_EVERYWHERE", "user_sessions", {}, request)
    response.delete_cookie(key="access_token")
    response.delete_cookie(key="refresh_token")
    return {"status": "success", "message": "Logged out from all devices successfully"}

@router.post("/forgot-password")
@limiter.limit("3/minute")
def forgot_password(
    req: ForgotPasswordRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_system_db)
):
    user = db.query(User).filter(User.email == req.email).first()
    if user:
        token_str = str(uuid.uuid4())
        auth_token = AuthToken(
            user_id=user.id,
            token=token_str,
            token_type='password_reset',
            expires_at=datetime.datetime.utcnow() + datetime.timedelta(hours=2)
        )
        db.add(auth_token)
        db.commit()
        background_tasks.add_task(email_service.send_password_reset, user.email, token_str)
        log_security_event(db, user.tenant_id, user.id, "PASSWORD_RESET_REQUEST", "users", {}, request)
    return {"message": "If an account matches, a reset link has been sent"}

@router.post("/reset-password")
@limiter.limit("3/minute")
def reset_password(
    req: ResetPasswordRequest,
    request: Request,
    db: Session = Depends(get_system_db)
):
    auth_token = db.query(AuthToken).filter(
        AuthToken.token == req.token,
        AuthToken.token_type == 'password_reset',
        AuthToken.used == False,
        AuthToken.expires_at > datetime.datetime.utcnow()
    ).first()
    
    if not auth_token:
        raise HTTPException(status_code=400, detail="Invalid or expired token")
        
    user = db.query(User).filter(User.id == auth_token.user_id).first()
    if not user:
        raise HTTPException(status_code=400, detail="User not found")
        
    try:
        security.validate_password_complexity(req.new_password)
        check_password_history(db, user.id, req.new_password)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
        
    hashed_pwd = security.get_password_hash(req.new_password)
    user.hashed_password = hashed_pwd
    auth_token.used = True
    add_to_password_history(db, user.id, hashed_pwd)
    db.query(UserSession).filter(UserSession.user_id == user.id).update({"is_active": False})
    db.commit()
    
    log_security_event(db, user.tenant_id, user.id, "PASSWORD_RESET_SUCCESS", "users", {}, request)
    return {"message": "Password reset successfully"}

@router.get("/verify-email", response_model=Token)
@limiter.limit("3/minute")
def verify_email(
    token: str,
    response: Response,
    request: Request,
    db: Session = Depends(get_system_db)
):
    auth_token = db.query(AuthToken).filter(
        AuthToken.token == token,
        AuthToken.token_type == 'email_verification',
        AuthToken.used == False,
        AuthToken.expires_at > datetime.datetime.utcnow()
    ).first()
    
    if not auth_token:
        raise HTTPException(status_code=400, detail="Invalid or expired token")
        
    user = db.query(User).filter(User.id == auth_token.user_id).first()
    if not user:
        raise HTTPException(status_code=400, detail="User not found")
        
    user.email_verified = True
    user.is_active = True
    auth_token.used = True
    db.commit()

    if user.mfa_enabled:
        # An emailed link proves control of the mailbox, not the second factor.
        log_security_event(db, user.tenant_id, user.id, "EMAIL_VERIFIED", "users", {"mfa_pending": True}, request)
        return issue_mfa_challenge(db, user, request)

    refresh_token = secrets.token_hex(32)
    now = datetime.datetime.now(datetime.timezone.utc)
    session = UserSession(
        user_id=user.id,
        token=refresh_token,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
        expires_at=now + datetime.timedelta(days=7),
        is_active=True
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    
    access_token = security.create_access_token(
        subject=user.id,
        session_id=str(session.id),
        tenant_id=str(user.tenant_id)
    )
    
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=15 * 60,
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=7 * 24 * 3600,
    )
    
    log_security_event(db, user.tenant_id, user.id, "EMAIL_VERIFIED", "users", {"session_id": str(session.id)}, request)
    return {"access_token": access_token, "token_type": "bearer", "tenant_id": user.tenant_id}

@router.post("/mfa/setup", response_model=MFASetupResponse)
def setup_mfa(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.mfa_enabled:
        raise HTTPException(status_code=400, detail="MFA is already enabled")
        
    secret = pyotp.random_base32()
    current_user.mfa_secret = secret
    db.commit()
    
    totp = pyotp.TOTP(secret)
    tenant = db.query(Tenant).filter(Tenant.id == current_user.tenant_id).first()
    issuer = tenant.name if tenant else "ArborAI"
    qr_code_url = totp.provisioning_uri(name=current_user.email, issuer_name=issuer)
    
    qr = qrcode.make(qr_code_url)
    buffered = BytesIO()
    qr.save(buffered, format="PNG")
    img_str = base64.b64encode(buffered.getvalue()).decode()
    
    return {
        "secret": secret,
        "qr_code": f"data:image/png;base64,{img_str}"
    }

@router.post("/mfa/verify", response_model=MFAVerifyResponse)
@limiter.limit("5/minute")
def verify_mfa(
    req: MFAVerifyRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.mfa_enabled:
        raise HTTPException(status_code=400, detail="MFA is already enabled")
    if not current_user.mfa_secret:
        raise HTTPException(status_code=400, detail="MFA setup not initiated")
        
    totp = pyotp.TOTP(current_user.mfa_secret)
    if not totp.verify(req.code):
        raise HTTPException(status_code=400, detail="Invalid verification code")
        
    current_user.mfa_enabled = True
    
    import secrets
    backup_codes = []
    for _ in range(10):
        code = secrets.token_hex(4)
        backup_codes.append(code)
        bc = BackupCode(
            user_id=current_user.id,
            code_hash=security.get_password_hash(code),
            used=False
        )
        db.add(bc)
        
    db.commit()
    return {"backup_codes": backup_codes}

@router.post("/mfa/disable")
@limiter.limit("5/minute")
def disable_mfa(
    req: MFAVerifyRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not current_user.mfa_enabled:
        raise HTTPException(status_code=400, detail="MFA is not enabled")
        
    totp = pyotp.TOTP(current_user.mfa_secret)
    if not totp.verify(req.code):
        raise HTTPException(status_code=400, detail="Invalid verification code")
        
    current_user.mfa_enabled = False
    current_user.mfa_secret = None
    
    db.query(BackupCode).filter(BackupCode.user_id == current_user.id).delete()
    db.commit()
    
    return {"message": "MFA disabled successfully"}
