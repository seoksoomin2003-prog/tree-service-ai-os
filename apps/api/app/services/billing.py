import stripe
from app.core.config import settings
from sqlalchemy.orm import Session
from app.repositories.billing import SubscriptionRepository, InvoiceRepository, UsageRepository
from app.models.domain import Subscription, Invoice, UsageRecord
from uuid import UUID
import datetime

stripe.api_key = settings.STRIPE_API_KEY

PLAN_LIMITS = {
    "starter": {"jobs": 50, "users": 3},
    "growth": {"jobs": 200, "users": 10},
    "scale": {"jobs": 10000, "users": 100}
}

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

        # Map `plan_id` to a real Stripe Price ID
        price_id = getattr(settings, f"STRIPE_PRICE_{plan_id.upper()}", f"price_mock_{plan_id}")
        session = stripe.checkout.Session.create(
            customer=customer_id,
            payment_method_types=["card"],
            line_items=[{"price": price_id, "quantity": 1}],
            mode="subscription",
            success_url=success_url,
            cancel_url=cancel_url,
            metadata={"tenant_id": str(tenant_id), "plan_id": plan_id}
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
        price_id = getattr(settings, f"STRIPE_PRICE_{new_plan_id.upper()}", f"price_mock_{new_plan_id}")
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
        event_type = event["type"]
        data = event["data"]["object"]
        
        # Idempotency is usually handled by keeping track of processed events,
        # but here we ensure that updates are based on the latest state.
        if event_type == "customer.subscription.updated":
            # For simplicity, bypassing tenant_id context as it's a global webhook
            # Normally we look up tenant by customer_id globally
            customer_id = data["customer"]
            sub = self.db.query(Subscription).filter(Subscription.stripe_customer_id == customer_id).first()
            if sub:
                sub.status = data["status"]
                sub.stripe_subscription_id = data["id"]
                sub.current_period_end = datetime.datetime.fromtimestamp(data["current_period_end"], datetime.timezone.utc)
                self.db.commit()
                
        elif event_type == "invoice.paid":
            customer_id = data["customer"]
            sub = self.db.query(Subscription).filter(Subscription.stripe_customer_id == customer_id).first()
            if sub:
                invoice_repo = InvoiceRepository(self.db, sub.tenant_id)
                existing = invoice_repo.get_by_stripe_invoice_id(data["id"])
                if not existing:
                    inv = Invoice(
                        tenant_id=sub.tenant_id,
                        stripe_invoice_id=data["id"],
                        amount_due=data["amount_due"] / 100.0,
                        amount_paid=data["amount_paid"] / 100.0,
                        status=data["status"],
                        invoice_pdf=data.get("invoice_pdf")
                    )
                    invoice_repo.create(inv)
                else:
                    existing.status = data["status"]
                    existing.amount_paid = data["amount_paid"] / 100.0
                    self.db.commit()

        elif event_type == "invoice.payment_failed":
            customer_id = data["customer"]
            sub = self.db.query(Subscription).filter(Subscription.stripe_customer_id == customer_id).first()
            if sub:
                sub.status = "past_due"
                # Downgrade tenant to inactive
                from app.models.domain import Tenant
                tenant = self.db.query(Tenant).filter(Tenant.id == sub.tenant_id).first()
                if tenant:
                    tenant.status = "inactive"
                self.db.commit()
                
        elif event_type == "customer.subscription.deleted":
            customer_id = data["customer"]
            sub = self.db.query(Subscription).filter(Subscription.stripe_customer_id == customer_id).first()
            if sub:
                sub.status = "canceled"
                from app.models.domain import Tenant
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
