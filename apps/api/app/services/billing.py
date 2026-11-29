import stripe
from app.core.config import settings
from sqlalchemy.orm import Session
from app.repositories.billing import SubscriptionRepository, InvoiceRepository, UsageRepository
from app.models.domain import Subscription, Invoice, UsageRecord, Tenant, ProcessedWebhookEvent, User
from app.services.email import email_service
from app.core.pricing import PRICING_CONFIG, get_converted_price
from sqlalchemy.exc import IntegrityError
from uuid import UUID
import datetime

stripe.api_key = settings.STRIPE_API_KEY

PLAN_LIMITS = {
    "starter": {"jobs": 50, "users": 3},
    "growth": {"jobs": 200, "users": 10},
    "scale": {"jobs": 10000, "users": 100}
}


# Currencies Stripe bills in whole units (no minor unit). Every other currency,
# including CNY, SAR and AED, is sent in its smallest unit (x100).
STRIPE_ZERO_DECIMAL_CURRENCIES = {"JPY", "KRW"}


def to_stripe_amount(amount: float, currency: str) -> int:
    if currency.upper() in STRIPE_ZERO_DECIMAL_CURRENCIES:
        return int(round(amount))
    return int(round(amount * 100))


class BillingService:
    def __init__(self, db: Session):
        self.db = db

    def create_checkout_session(self, tenant_id: UUID, plan_id: str, success_url: str, cancel_url: str) -> str:
        # Check if customer already exists for this tenant
        repo = SubscriptionRepository(self.db, tenant_id)
        sub = repo.get_all()
        
        if sub and len(sub) > 0 and sub[0].stripe_customer_id:
            customer_id = sub[0].stripe_customer_id
        else:
            customer = stripe.Customer.create(metadata={"tenant_id": str(tenant_id)})
            customer_id = customer.id
            new_sub = Subscription(
                tenant_id=tenant_id,
                stripe_customer_id=customer_id,
                plan_id=plan_id
            )
            repo.create(new_sub)

        # Map `plan_id` to currency and converted amount
        tenant = self.db.query(Tenant).filter(Tenant.id == tenant_id).first()
        currency = (tenant.default_currency if tenant and tenant.default_currency else "USD").upper()
        
        plan_key = plan_id.lower()
        base_usd = 149.00 if plan_key == "starter" else 349.00
        converted_amount = get_converted_price(base_usd, currency)
        
        price_data = {
            "currency": currency.lower(),
            "product_data": {
                "name": f"ArborAI {plan_id.title()} Subscription"
            },
            "unit_amount": to_stripe_amount(converted_amount, currency),
            "recurring": {"interval": "month"}
        }
            
        session = stripe.checkout.Session.create(
            customer=customer_id,
            payment_method_types=["card"],
            line_items=[{"price_data": price_data, "quantity": 1}],
            mode="subscription",
            success_url=success_url,
            cancel_url=cancel_url,
            metadata={"tenant_id": str(tenant_id), "plan_id": plan_id, "currency": currency, "amount": str(converted_amount)}
        )
        return session.url

    def create_portal_session(self, tenant_id: UUID, return_url: str) -> str:
        repo = SubscriptionRepository(self.db, tenant_id)
        subs = repo.get_all()
        if not subs or not subs[0].stripe_customer_id:
            raise ValueError("No active customer found")
        
        session = stripe.billing_portal.Session.create(
            customer=subs[0].stripe_customer_id,
            return_url=return_url
        )
        return session.url

    def update_subscription_plan(self, tenant_id: UUID, new_plan_id: str):
        repo = SubscriptionRepository(self.db, tenant_id)
        subs = repo.get_all()
        if not subs or not subs[0].stripe_subscription_id:
            raise ValueError("No active subscription")
        
        subscription = stripe.Subscription.retrieve(subs[0].stripe_subscription_id)
        
        tenant = self.db.query(Tenant).filter(Tenant.id == tenant_id).first()
        currency = tenant.default_currency if tenant else "USD"
        
        price_id = f"price_mock_{new_plan_id}_{currency}"
        plan_key = new_plan_id.lower()
        if plan_key in PRICING_CONFIG:
            price_id = PRICING_CONFIG[plan_key]["prices"].get(currency, {}).get("stripe_price_id", price_id)
            
        stripe.Subscription.modify(
            subs[0].stripe_subscription_id,
            items=[{
                "id": subscription["items"]["data"][0].id,
                "price": price_id
            }]
        )
        
        subs[0].plan_id = new_plan_id
        self.db.commit()

    def cancel_subscription(self, tenant_id: UUID):
        repo = SubscriptionRepository(self.db, tenant_id)
        subs = repo.get_all()
        if not subs or not subs[0].stripe_subscription_id:
            raise ValueError("No active subscription")
            
        stripe.Subscription.modify(
            subs[0].stripe_subscription_id,
            cancel_at_period_end=True
        )
        
        subs[0].cancel_at_period_end = True
        self.db.commit()

    def handle_webhook(self, event: dict):
        event_id = event.get("id")
        event_type = event.get("type")
        data = event.get("data", {}).get("object", {})

        if not event_id or not event_type:
            return

        # Webhook Idempotency: Deduplicate events via processed_webhook_events table
        existing_event = self.db.query(ProcessedWebhookEvent).filter(ProcessedWebhookEvent.event_id == event_id).first()
        if existing_event:
            # Duplicate event already processed successfully; return safely
            return

        try:
            # Atomic transaction record for webhook idempotency
            processed_record = ProcessedWebhookEvent(event_id=event_id, event_type=event_type)
            self.db.add(processed_record)
            self.db.flush()
        except IntegrityError:
            self.db.rollback()
            return

        # Event processing based on type
        if event_type in ("customer.subscription.created", "customer.subscription.updated"):
            customer_id = data.get("customer")
            sub = self.db.query(Subscription).filter(Subscription.stripe_customer_id == customer_id).first()
            if sub:
                sub.status = data.get("status", "active")
                sub.stripe_subscription_id = data.get("id")
                current_period_end = data.get("current_period_end")
                if current_period_end:
                    sub.current_period_end = datetime.datetime.fromtimestamp(current_period_end, datetime.timezone.utc)
                self.db.commit()

        elif event_type in ("invoice.paid", "invoice.payment_succeeded"):
            customer_id = data.get("customer")
            sub = self.db.query(Subscription).filter(Subscription.stripe_customer_id == customer_id).first()
            if sub:
                sub.status = "active"
                tenant = self.db.query(Tenant).filter(Tenant.id == sub.tenant_id).first()
                if tenant and tenant.status == "inactive":
                    tenant.status = "active"

                invoice_repo = InvoiceRepository(self.db, sub.tenant_id)
                stripe_inv_id = data.get("id")
                if stripe_inv_id:
                    existing = invoice_repo.get_by_stripe_invoice_id(stripe_inv_id)
                    amount_due = (data.get("amount_due") or 0) / 100.0
                    amount_paid = (data.get("amount_paid") or 0) / 100.0
                    inv_status = data.get("status", "paid")
                    pdf_url = data.get("invoice_pdf")
                    if not existing:
                        inv = Invoice(
                            tenant_id=sub.tenant_id,
                            stripe_invoice_id=stripe_inv_id,
                            amount_due=amount_due,
                            amount_paid=amount_paid,
                            status=inv_status,
                            invoice_pdf=pdf_url
                        )
                        invoice_repo.create(inv)
                    else:
                        existing.status = inv_status
                        existing.amount_paid = amount_paid
                        self.db.commit()

        elif event_type == "invoice.payment_failed":
            customer_id = data.get("customer")
            sub = self.db.query(Subscription).filter(Subscription.stripe_customer_id == customer_id).first()
            if sub:
                sub.status = "past_due"
                tenant = self.db.query(Tenant).filter(Tenant.id == sub.tenant_id).first()
                if tenant:
                    tenant.status = "inactive"
                self.db.commit()

                # Automated Dunning Email Workflow
                owner = self.db.query(User).filter(User.tenant_id == sub.tenant_id, User.role == "Owner").first()
                recipient_email = owner.email if owner else (tenant.email if tenant else None)
                if recipient_email:
                    try:
                        email_service.send_email(
                            to_email=recipient_email,
                            subject="Action Required: ArborAI Payment Failed",
                            body_html="<p>Your subscription payment for ArborAI has failed. Please update your payment method in the Billing Portal to maintain access.</p>"
                        )
                    except Exception:
                        pass

        elif event_type == "customer.subscription.deleted":
            customer_id = data.get("customer")
            sub = self.db.query(Subscription).filter(Subscription.stripe_customer_id == customer_id).first()
            if sub:
                sub.status = "canceled"
                tenant = self.db.query(Tenant).filter(Tenant.id == sub.tenant_id).first()
                if tenant:
                    tenant.status = "inactive"
                self.db.commit()

    def track_usage(self, tenant_id: UUID, feature_name: str, increment: int = 1):
        repo = UsageRepository(self.db, tenant_id)
        usage = repo.get_by_feature(feature_name)
        if not usage:
            usage = UsageRecord(
                tenant_id=tenant_id,
                feature_name=feature_name,
                usage_count=increment,
                reset_date=datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=30)
            )
            repo.create(usage)
        else:
            usage.usage_count = float(usage.usage_count) + increment
            self.db.commit()

    def check_plan_limits(self, tenant_id: UUID, feature_name: str) -> bool:
        sub_repo = SubscriptionRepository(self.db, tenant_id)
        subs = sub_repo.get_all()
        plan_id = subs[0].plan_id if subs else "starter"
        
        limit = PLAN_LIMITS.get(plan_id, PLAN_LIMITS["starter"]).get(feature_name, float('inf'))
        
        usage_repo = UsageRepository(self.db, tenant_id)
        usage = usage_repo.get_by_feature(feature_name)
        current_usage = float(usage.usage_count) if usage else 0.0
        
        return current_usage < limit
