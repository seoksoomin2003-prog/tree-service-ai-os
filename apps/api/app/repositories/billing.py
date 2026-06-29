from sqlalchemy.orm import Session
from app.repositories.base import BaseRepository
from app.models.domain import Subscription, Invoice, UsageRecord
from uuid import UUID

class SubscriptionRepository(BaseRepository[Subscription]):
    def __init__(self, db: Session, tenant_id: UUID):
        super().__init__(Subscription, db, tenant_id)
        
    def get_by_stripe_customer_id(self, stripe_customer_id: str) -> Subscription:
        return self.db.query(Subscription).filter(Subscription.stripe_customer_id == stripe_customer_id).first()

class InvoiceRepository(BaseRepository[Invoice]):
    def __init__(self, db: Session, tenant_id: UUID):
        super().__init__(Invoice, db, tenant_id)
        
    def get_by_stripe_invoice_id(self, stripe_invoice_id: str) -> Invoice:
        return self.db.query(Invoice).filter(Invoice.stripe_invoice_id == stripe_invoice_id).first()

class UsageRepository(BaseRepository[UsageRecord]):
    def __init__(self, db: Session, tenant_id: UUID):
        super().__init__(UsageRecord, db, tenant_id)
        
    def get_by_feature(self, feature_name: str) -> UsageRecord:
        return self.db.query(UsageRecord).filter(
            UsageRecord.tenant_id == self.tenant_id,
            UsageRecord.feature_name == feature_name
        ).first()
