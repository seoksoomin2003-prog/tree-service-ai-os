from fastapi import APIRouter, Request, Header, HTTPException, Depends
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.core.config import settings
from app.middleware.tenant import get_tenant_id
from app.core.auth import get_current_user
from app.models.domain import User
from app.services.billing import BillingService
from app.schemas.domain import CheckoutRequest, PortalRequest, PlanUpdateRequest, SubscriptionResponse, SubscriptionStatusResponse, InvoiceResponse, UsageResponse
from typing import Optional, List
from uuid import UUID
import stripe
from app.core.rate_limit import limiter

router = APIRouter()

@router.get("/subscription", response_model=SubscriptionStatusResponse)
def get_subscription(
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(get_current_user)
):
    from app.repositories.billing import SubscriptionRepository
    repo = SubscriptionRepository(db, tenant_id)
    subs = repo.get_all()
    if not subs:
        return SubscriptionStatusResponse(status="inactive")
    return subs[0]

@router.get("/usage", response_model=List[UsageResponse])
def get_usage(
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(get_current_user)
):
    from app.repositories.billing import UsageRepository
    repo = UsageRepository(db, tenant_id)
    return repo.get_all()

@router.get("/invoices", response_model=List[InvoiceResponse])
def get_invoices(
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(get_current_user)
):
    from app.repositories.billing import InvoiceRepository
    repo = InvoiceRepository(db, tenant_id)
    return repo.get_all()

@router.post("/checkout-session")
@limiter.limit("5/minute")
def create_checkout_session(
    req: CheckoutRequest,
    request: Request,
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(get_current_user)
):
    service = BillingService(db)
    url = service.create_checkout_session(tenant_id, req.plan_id, req.success_url, req.cancel_url)
    return {"url": url}

@router.post("/portal-session")
@limiter.limit("5/minute")
def create_portal_session(
    req: PortalRequest,
    request: Request,
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(get_current_user)
):
    service = BillingService(db)
    url = service.create_portal_session(tenant_id, req.return_url)
    return {"url": url}

@router.post("/subscription/change")
def update_subscription(
    req: PlanUpdateRequest,
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(get_current_user)
):
    service = BillingService(db)
    service.update_subscription_plan(tenant_id, req.plan_id)
    return {"status": "success", "new_plan": req.plan_id}

@router.post("/subscription/cancel")
def cancel_subscription(
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(get_current_user)
):
    service = BillingService(db)
    service.cancel_subscription(tenant_id)
    return {"status": "success", "message": "Subscription will cancel at period end"}

@router.post("/webhook")
async def stripe_webhook(
    request: Request,
    stripe_signature: Optional[str] = Header(None),
    db: Session = Depends(get_db)
):
    if not stripe_signature:
        raise HTTPException(status_code=400, detail="Missing stripe signature")
        
    payload = await request.body()
    try:
        event = stripe.Webhook.construct_event(
            payload, stripe_signature, settings.STRIPE_WEBHOOK_SECRET
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid webhook payload: {str(e)}")

    service = BillingService(db)
    service.handle_webhook(event)
            
    return {"status": "success"}
