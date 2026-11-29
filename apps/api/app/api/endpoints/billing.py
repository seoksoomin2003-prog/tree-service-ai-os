from fastapi import APIRouter, Request, Header, HTTPException, Depends
from sqlalchemy.orm import Session
from app.db.session import get_db, get_system_db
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
@limiter.limit("5/minute")
def update_subscription(
    req: PlanUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(get_current_user)
):
    service = BillingService(db)
    service.update_subscription_plan(tenant_id, req.plan_id)
    return {"status": "success", "new_plan": req.plan_id}

@router.post("/subscription/cancel")
@limiter.limit("5/minute")
def cancel_subscription(
    request: Request,
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(get_current_user)
):
    service = BillingService(db)
    service.cancel_subscription(tenant_id)
    return {"status": "success", "message": "Subscription will cancel at period end"}

@router.post("/webhook")
@limiter.limit("60/minute")
async def stripe_webhook(
    request: Request,
    stripe_signature: Optional[str] = Header(None),
    db: Session = Depends(get_system_db)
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

@router.get("/pricing")
def get_pricing_plans(
    request: Request,
    locale: Optional[str] = None,
    db: Session = Depends(get_system_db)
):
    from app.core.pricing import BASE_USD_PRICES, resolve_currency_from_locale, format_currency_python, get_localized_period, get_converted_price
    from app.models.domain import Tenant
    from app.core.security import ALGORITHM
    import jwt
    
    # Try to resolve tenant from auth header manually if present
    auth_header = request.headers.get("authorization", "")
    tenant_id = None
    if auth_header.startswith("Bearer "):
        token = auth_header.split(" ", 1)[1]
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
            tenant_id = payload.get("tenant_id")
        except Exception:
            pass
            
    tenant = None
    if tenant_id:
        try:
            tenant = db.query(Tenant).filter(Tenant.id == UUID(str(tenant_id))).first()
        except Exception:
            pass
            
    # Resolve locale and currency with Regional Settings cascade priority
    active_locale = "en-US"
    if tenant and tenant.locale:
        active_locale = tenant.locale
    elif locale:
        active_locale = locale
        
    currency = "USD"
    if tenant and tenant.default_currency:
        currency = tenant.default_currency
    else:
        currency = resolve_currency_from_locale(active_locale)
        
    response_plans = []
    for plan_key, plan_info in BASE_USD_PRICES.items():
        base_usd = plan_info["base_usd"]
        amount = get_converted_price(base_usd, currency)
        stripe_price_id = f"price_dynamic_{plan_key}_{currency.lower()}"
        
        formatted_price = format_currency_python(amount, currency, active_locale)
        billing_period = get_localized_period(active_locale)
        
        response_plans.append({
            "plan_id": plan_key,
            "name": plan_info["name"],
            "amount": amount,
            "base_usd": base_usd,
            "currency": currency,
            "localized_price": formatted_price,
            "billing_period": billing_period,
            "stripe_price_id": stripe_price_id,
            "locale": active_locale
        })
        
    return response_plans
