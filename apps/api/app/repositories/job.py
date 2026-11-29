from app.repositories.base import BaseRepository
from app.models.domain import Job
from sqlalchemy.orm import Session
from uuid import UUID

class JobRepository(BaseRepository[Job]):
    def __init__(self, db: Session, tenant_id: UUID = None):
        super().__init__(Job, db, tenant_id)

    def get_jobs_by_client(self, client_id: UUID):
        query = self.db.query(self.model).filter(self.model.client_id == client_id)
        if self.tenant_id:
            query = query.filter(self.model.tenant_id == self.tenant_id)
        if hasattr(self.model, 'deleted_at'):
            query = query.filter(self.model.deleted_at == None)
        return query.all()
