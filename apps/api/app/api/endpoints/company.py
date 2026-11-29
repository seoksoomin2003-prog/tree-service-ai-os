from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.core.auth import get_current_user, RoleChecker
from app.models.domain import User, Tenant
from pydantic import BaseModel
from typing import Optional
from app.schemas.domain import CompanyResponse
from app.services.storage import StorageService
from app.core.regional import COUNTRY_DEFAULTS

router = APIRouter()
storage_service = StorageService()

require_admin = RoleChecker(["Owner", "Admin"])

class CompanyUpdate(BaseModel):
    name: Optional[str] = None
    logo_url: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    website: Optional[str] = None
    country: Optional[str] = None
    tax_number: Optional[str] = None
    vat_number: Optional[str] = None
    business_region: Optional[str] = None
    default_currency: Optional[str] = None
    default_language: Optional[str] = None
    timezone: Optional[str] = None
    date_format: Optional[str] = None
    number_format: Optional[str] = None
    locale: Optional[str] = None
    measurement_system: Optional[str] = None
    time_format: Optional[str] = None

def _resolve_logo_url(logo_value: Optional[str], tenant_id) -> Optional[str]:
    if not logo_value:
        return None
    if StorageService.is_external_reference(logo_value):
        return logo_value
    # Never sign a path outside this tenant's own storage folder.
    if not StorageService.owned_by_tenant(logo_value, tenant_id):
        return None
    try:
        return storage_service.get_signed_url(logo_value)
    except Exception:
        return None


def validate_logo_reference(logo_value: Optional[str], tenant_id) -> None:
    if not logo_value or StorageService.is_external_reference(logo_value):
        return
    if not StorageService.owned_by_tenant(logo_value, tenant_id):
        raise HTTPException(status_code=400, detail="Logo must be a file uploaded by this workspace.")


@router.get("/", response_model=CompanyResponse)
def get_company(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    tenant = db.query(Tenant).filter(Tenant.id == current_user.tenant_id).first()
    if not tenant:
        raise HTTPException(status_code=404, detail="Company not found")
    return {
        "id": str(tenant.id),
        "name": tenant.name,
        "logo_url": _resolve_logo_url(tenant.logo_url, tenant.id),
        "logo_path": tenant.logo_url,
        "address": tenant.address,
        "phone": tenant.phone,
        "email": tenant.email,
        "website": tenant.website,
        "tax_number": tenant.tax_number,
        "vat_number": tenant.vat_number,
        "business_region": tenant.business_region,
        "country": tenant.country,
        "default_currency": tenant.default_currency,
        "default_language": tenant.default_language,
        "timezone": tenant.timezone,
        "date_format": tenant.date_format,
        "number_format": tenant.number_format,
        "locale": tenant.locale,
        "measurement_system": tenant.measurement_system,
        "time_format": tenant.time_format,
        "onboarding_complete": bool(tenant.onboarding_complete),
    }

@router.put("/")
def update_company(
    data: CompanyUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    tenant = db.query(Tenant).filter(Tenant.id == current_user.tenant_id).first()
    if not tenant:
        raise HTTPException(status_code=404, detail="Company not found")
    
    update_data = data.model_dump(exclude_unset=True)
    validate_logo_reference(update_data.get("logo_url"), tenant.id)
    if "country" in update_data:
        country = update_data["country"]
        if country not in COUNTRY_DEFAULTS:
            raise HTTPException(status_code=400, detail="Unsupported country")
        update_data["business_region"] = country

    for key, value in update_data.items():
        setattr(tenant, key, value)
        
    db.commit()
    db.refresh(tenant)
    return {"status": "success", "message": "Company updated successfully"}
