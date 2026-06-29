from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta
import datetime
import uuid
import pyotp
import qrcode
import base64
from io import BytesIO

from app.db.session import get_db
from app.models.domain import User, Tenant, AuthToken, BackupCode
from app.core import security
from app.core.regional import COUNTRY_DEFAULTS, get_country_defaults
from app.schemas.domain import (
    Token, RegisterRequest, ForgotPasswordRequest, ResetPasswordRequest, 
    VerifyEmailRequest, MFAVerifyRequest, MFASetupResponse, MFAVerifyResponse
)
from app.core.auth import get_current_user
from uuid import UUID
from app.core.rate_limit import limiter

router = APIRouter()

import re
import random
import string

def generate_subdomain(business_name: str, db: Session) -> str:
    base_slug = re.sub(r'[^a-z0-9]+', '-', business_name.lower()).strip('-')
    if not base_slug:
        base_slug = "workspace"
        
    candidates = [
        base_slug,
        f"{base_slug}-2",
        f"{base_slug}-tree",
        f"{base_slug}-us"
    ]
    
    for candidate in candidates:
        existing = db.query(Tenant).filter(Tenant.subdomain == candidate).first()
        if not existing:
            return candidate
            
    while True:
        random_suffix = ''.join(random.choices(string.ascii_lowercase + string.digits, k=4))
        candidate = f"{base_slug}-{random_suffix}"
        existing = db.query(Tenant).filter(Tenant.subdomain == candidate).first()
        if not existing:
            return candidate

@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")
def register_tenant(
    req: RegisterRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    if req.country not in COUNTRY_DEFAULTS:
        raise HTTPException(status_code=400, detail="Unsupported country")

    # Check if email exists
    existing_user = db.query(User).filter(User.email == req.business_email).first()
    if existing_user:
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
        email_verified=False
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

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

    # Send verification email via Resend
    background_tasks.add_task(email_service.send_verification, new_user.email, token_str)

    # Send welcome email as well
    background_tasks.add_task(email_service.send_welcome, new_user.email, new_user.name or new_user.email)

    # Send workspace created email
    background_tasks.add_task(email_service.send_workspace_created, new_user.email, new_tenant.name)

    return {"access_token": "", "token_type": "bearer", "tenant_id": new_tenant.id}

@router.post("/login", response_model=Token)
@limiter.limit("10/minute")
def login_for_access_token(
    request: Request,
    db: Session = Depends(get_db),
    form_data: OAuth2PasswordRequestForm = Depends()
):
    user = db.query(User).filter(User.email == form_data.username).first()
    if not user or not security.verify_password(form_data.password, user.hashed_password):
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
    
    access_token = security.create_access_token(subject=user.id, tenant_id=str(user.tenant_id))
    return {"access_token": access_token, "token_type": "bearer", "tenant_id": user.tenant_id}

from app.core.auth import get_current_user

@router.post("/refresh", response_model=Token)
@limiter.limit("20/minute")
def refresh_token(
    request: Request,
    current_user: User = Depends(get_current_user)
):
    # Re-issue a fresh token using the authenticated user context
    access_token = security.create_access_token(subject=current_user.id, tenant_id=str(current_user.tenant_id))
    return {"access_token": access_token, "token_type": "bearer", "tenant_id": current_user.tenant_id}

from fastapi import BackgroundTasks
from app.services.email import email_service

@router.post("/forgot-password")
@limiter.limit("3/minute")
def forgot_password(
    req: ForgotPasswordRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.email == req.email).first()
    if user:
        # Generate token
        token_str = str(uuid.uuid4())
        auth_token = AuthToken(
            user_id=user.id,
            token=token_str,
            token_type='password_reset',
            expires_at=datetime.datetime.utcnow() + datetime.timedelta(hours=2)
        )
        db.add(auth_token)
        db.commit()
        
        # Dispatch email in background
        background_tasks.add_task(email_service.send_password_reset, user.email, token_str)
    
    return {"message": "If an account matches, a reset link has been sent"}

@router.post("/reset-password")
@limiter.limit("3/minute")
def reset_password(
    req: ResetPasswordRequest,
    request: Request,
    db: Session = Depends(get_db)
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
        
    user.hashed_password = security.get_password_hash(req.new_password)
    auth_token.used = True
    db.commit()
    
    return {"message": "Password reset successfully"}

@router.get("/verify-email", response_model=Token)
@limiter.limit("3/minute")
def verify_email(
    token: str,
    request: Request,
    db: Session = Depends(get_db)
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
    
    access_token = security.create_access_token(subject=user.id, tenant_id=str(user.tenant_id))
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
def verify_mfa(
    req: MFAVerifyRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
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
