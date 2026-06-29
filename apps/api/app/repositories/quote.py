from sqlalchemy.orm import Session
from app.repositories.base import BaseRepository
from app.models.domain import Quote
from uuid import UUID

class QuoteRepository(BaseRepository[Quote]):
    def __init__(self, db: Session, tenant_id: UUID):
        super().__init__(Quote, db, tenant_id)
