from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.core.regional import (
    COUNTRY_DEFAULTS,
    SUPPORTED_CURRENCIES,
    SUPPORTED_LANGUAGES,
    SUPPORTED_TIMEZONES,
)
from app.db.session import get_db
from app.models.domain import Tenant, User
from app.schemas.domain import OnboardingStateResponse, OnboardingUpdateRequest
from app.services.storage import StorageService

router = APIRouter()
storage_service = StorageService()


def _resolve_logo_url(logo_value: str | None) -> str | None:
    if not logo_value:
        return None
    if logo_value.startswith("http://") or logo_value.startswith("https://") or logo_value.startswith("data:"):
        return logo_value
    try:
        return storage_service.get_signed_url(logo_value)
    except Exception:
        return logo_value


@router.get("/", response_model=OnboardingStateResponse)
def get_onboarding_state(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    tenant = db.query(Tenant).filter(Tenant.id == current_user.tenant_id).first()
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    return {
        "business_name": tenant.name,
        "owner_name": current_user.name,
        "business_email": current_user.email,
        "subdomain": tenant.subdomain,
        "logo_url": _resolve_logo_url(tenant.logo_url),
        "logo_path": tenant.logo_url,
        "address": tenant.address,
        "phone": tenant.phone,
        "website": tenant.website,
        "tax_id": tenant.tax_number,
        "country": tenant.country,
        "language": tenant.default_language,
        "currency": tenant.default_currency,
        "timezone": tenant.timezone,
        "date_format": tenant.date_format,
        "measurement_units": tenant.measurement_units,
        "locale": tenant.locale,
        "measurement_system": tenant.measurement_system,
        "time_format": tenant.time_format,
        "crew_size": tenant.crew_size,
        "typical_jobs": tenant.typical_jobs,
        "working_hours": tenant.working_hours,
        "notification_preferences": tenant.notification_preferences,
        "onboarding_complete": bool(tenant.onboarding_complete),
    }


@router.put("/", response_model=OnboardingStateResponse)
def complete_onboarding(
    payload: OnboardingUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if payload.country not in COUNTRY_DEFAULTS:
        raise HTTPException(status_code=400, detail="Unsupported country")
    if payload.language not in SUPPORTED_LANGUAGES:
        raise HTTPException(status_code=400, detail="Unsupported language")
    if payload.currency not in SUPPORTED_CURRENCIES:
        raise HTTPException(status_code=400, detail="Unsupported currency")
    if payload.timezone not in SUPPORTED_TIMEZONES:
        raise HTTPException(status_code=400, detail="Unsupported timezone")

    tenant = db.query(Tenant).filter(Tenant.id == current_user.tenant_id).first()
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    existing_user = db.query(User).filter(User.email == payload.business_email, User.id != current_user.id).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Business email is already in use")
        
    existing_subdomain = db.query(Tenant).filter(Tenant.subdomain == payload.subdomain, Tenant.id != tenant.id).first()
    if existing_subdomain:
        raise HTTPException(status_code=400, detail="Workspace URL is already taken")

    tenant.name = payload.business_name
    tenant.subdomain = payload.subdomain
    tenant.logo_url = payload.logo_url
    tenant.address = payload.address
    tenant.phone = payload.phone
    tenant.website = payload.website
    tenant.tax_number = payload.tax_id
    tenant.email = payload.business_email
    tenant.country = payload.country
    tenant.business_region = payload.country
    tenant.default_language = payload.language
    tenant.default_currency = payload.currency
    tenant.timezone = payload.timezone
    tenant.date_format = payload.date_format
    tenant.measurement_units = payload.measurement_units
    tenant.locale = payload.locale
    tenant.measurement_system = payload.measurement_system
    tenant.time_format = payload.time_format
    tenant.crew_size = payload.crew_size
    tenant.typical_jobs = payload.typical_jobs
    tenant.working_hours = payload.working_hours
    tenant.notification_preferences = payload.notification_preferences
    tenant.onboarding_complete = True

    current_user.name = payload.owner_name
    current_user.email = payload.business_email

    db.commit()
    db.refresh(tenant)
    db.refresh(current_user)

    return {
        "business_name": tenant.name,
        "owner_name": current_user.name,
        "business_email": current_user.email,
        "subdomain": tenant.subdomain,
        "logo_url": _resolve_logo_url(tenant.logo_url),
        "logo_path": tenant.logo_url,
        "address": tenant.address,
        "phone": tenant.phone,
        "website": tenant.website,
        "tax_id": tenant.tax_number,
        "country": tenant.country,
        "language": tenant.default_language,
        "currency": tenant.default_currency,
        "timezone": tenant.timezone,
        "date_format": tenant.date_format,
        "measurement_units": tenant.measurement_units,
        "locale": tenant.locale,
        "measurement_system": tenant.measurement_system,
        "time_format": tenant.time_format,
        "crew_size": tenant.crew_size,
        "typical_jobs": tenant.typical_jobs,
        "working_hours": tenant.working_hours,
        "notification_preferences": tenant.notification_preferences,
        "onboarding_complete": bool(tenant.onboarding_complete),
    }
