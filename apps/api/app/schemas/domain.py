from pydantic import BaseModel, EmailStr
from uuid import UUID
from typing import Optional, List
import datetime

class Token(BaseModel):
    access_token: str
    token_type: str
    tenant_id: Optional[UUID] = None

class TokenData(BaseModel):
    username: Optional[str] = None

class UserBase(BaseModel):
    email: EmailStr
    role: str

class UserCreate(UserBase):
    password: str
    tenant_id: UUID

class RegisterRequest(BaseModel):
    business_name: str
    owner_name: str
    business_email: EmailStr
    country: str
    password: str


class CompanyResponse(BaseModel):
    id: UUID
    name: str
    logo_url: Optional[str] = None
    logo_path: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[EmailStr] = None
    website: Optional[str] = None
    business_region: Optional[str] = None
    country: Optional[str] = None
    default_currency: Optional[str] = None
    default_language: Optional[str] = None
    timezone: Optional[str] = None
    date_format: Optional[str] = None
    number_format: Optional[str] = None
    onboarding_complete: bool = False


class OnboardingStateResponse(BaseModel):
    business_name: str
    owner_name: Optional[str] = None
    business_email: EmailStr
    subdomain: str
    logo_url: Optional[str] = None
    logo_path: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    website: Optional[str] = None
    tax_id: Optional[str] = None
    country: Optional[str] = None
    language: Optional[str] = None
    currency: Optional[str] = None
    timezone: Optional[str] = None
    date_format: Optional[str] = None
    measurement_units: Optional[str] = None
    crew_size: Optional[str] = None
    typical_jobs: Optional[str] = None
    working_hours: Optional[str] = None
    notification_preferences: Optional[str] = None
    onboarding_complete: bool = False

class OnboardingUpdateRequest(BaseModel):
    business_name: str
    owner_name: str
    business_email: EmailStr
    subdomain: str
    logo_url: Optional[str] = None
    address: str
    phone: str
    website: Optional[str] = None
    tax_id: Optional[str] = None
    country: str
    language: str
    currency: str
    timezone: str
    date_format: str
    measurement_units: str
    crew_size: Optional[str] = None
    typical_jobs: Optional[str] = None
    working_hours: Optional[str] = None
    notification_preferences: Optional[str] = None

class UserResponse(UserBase):
    id: UUID
    tenant_id: UUID
    is_active: bool
    created_at: datetime.datetime

    class Config:
        from_attributes = True

class JobBase(BaseModel):
    title: str
    client_id: UUID
    status: Optional[str] = "scheduled"
    location: Optional[str] = None
    checklists: Optional[list] = None
    scheduled_at: Optional[datetime.datetime] = None

class JobUpdate(BaseModel):
    status: Optional[str] = None
    location: Optional[str] = None
    checklists: Optional[list] = None
    scheduled_at: Optional[datetime.datetime] = None

class JobCreate(JobBase):
    pass

class JobResponse(JobBase):
    id: UUID
    tenant_id: UUID
    created_at: datetime.datetime

    class Config:
        from_attributes = True

class ClientBase(BaseModel):
    name: str
    email: EmailStr
    phone: Optional[str] = None
    address: Optional[str] = None

class ClientCreate(ClientBase):
    pass

class ClientUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    address: Optional[str] = None

class ClientResponse(ClientBase):
    id: UUID
    tenant_id: UUID
    created_at: datetime.datetime

    class Config:
        from_attributes = True

class ImageMetadataResponse(BaseModel):
    id: UUID
    tenant_id: UUID
    user_id: Optional[UUID]
    file_name: str
    file_type: str
    file_size: float
    bucket_path: str
    created_at: datetime.datetime

    class Config:
        from_attributes = True

class CheckoutRequest(BaseModel):
    plan_id: str
    success_url: str
    cancel_url: str

class PortalRequest(BaseModel):
    return_url: str

class PlanUpdateRequest(BaseModel):
    plan_id: str

class SubscriptionResponse(BaseModel):
    id: UUID
    stripe_customer_id: str
    stripe_subscription_id: Optional[str]
    plan_id: str
    status: str
    current_period_end: Optional[datetime.datetime]
    cancel_at_period_end: bool
    
    class Config:
        from_attributes = True

class SubscriptionStatusResponse(BaseModel):
    id: Optional[UUID] = None
    stripe_customer_id: Optional[str] = None
    stripe_subscription_id: Optional[str] = None
    plan_id: Optional[str] = None
    status: str
    current_period_end: Optional[datetime.datetime] = None
    cancel_at_period_end: bool = False

class InvoiceResponse(BaseModel):
    id: UUID
    stripe_invoice_id: str
    amount_due: float
    amount_paid: float
    status: str
    invoice_pdf: Optional[str]
    created_at: datetime.datetime
    
    class Config:
        from_attributes = True

class UsageResponse(BaseModel):
    id: UUID
    feature_name: str
    usage_count: float
    reset_date: datetime.datetime
    
    class Config:
        from_attributes = True

class QuoteBase(BaseModel):
    job_id: UUID
    base_cost: float
    hazard_premium: float
    total_estimated: float
    status: Optional[str] = "draft"
    pdf_url: Optional[str] = None

class QuoteCreate(QuoteBase):
    pass

class QuoteUpdate(BaseModel):
    status: Optional[str] = None
    pdf_url: Optional[str] = None

class QuoteResponse(QuoteBase):
    id: UUID
    tenant_id: UUID
    created_at: datetime.datetime
    
    class Config:
        from_attributes = True

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str

class VerifyEmailRequest(BaseModel):
    token: str

class MFAVerifyRequest(BaseModel):
    code: str

class MFASetupResponse(BaseModel):
    secret: str
    qr_code: str

class MFAVerifyResponse(BaseModel):
    backup_codes: List[str]
