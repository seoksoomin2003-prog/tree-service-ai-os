from sqlalchemy.orm import Session
from app.repositories.base import BaseRepository
from app.models.domain import Client
from uuid import UUID

class CustomerRepository(BaseRepository[Client]):
    def __init__(self, db: Session, tenant_id: UUID):
        super().__init__(Client, db, tenant_id)
