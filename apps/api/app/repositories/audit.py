from sqlalchemy.orm import Session
from app.repositories.base import BaseRepository
from app.models.domain import AuditLog
from uuid import UUID

class AuditLogRepository(BaseRepository[AuditLog]):
    def __init__(self, db: Session, tenant_id: UUID):
        super().__init__(AuditLog, db, tenant_id)
