from typing import Generic, TypeVar, Type, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import text
from uuid import UUID

from app.db.session import set_tenant_context

T = TypeVar('T')

class BaseRepository(Generic[T]):
    def __init__(self, model: Type[T], db: Session, tenant_id: UUID = None):
        self.model = model
        self.db = db
        self.tenant_id = tenant_id
        if tenant_id:
            # Tell the database which tenant this session works for (row-level security).
            set_tenant_context(self.db, tenant_id)

    def get_all(self, limit: int = 100, offset: int = 0) -> List[T]:
        if limit > 100 or limit <= 0:
            limit = 100
        if offset < 0:
            offset = 0
            
        query = self.db.query(self.model)
        if hasattr(self.model, 'tenant_id') and self.tenant_id:
            query = query.filter(self.model.tenant_id == self.tenant_id)
        # Check if soft delete supported on model
        if hasattr(self.model, 'deleted_at'):
            query = query.filter(self.model.deleted_at == None)
        return query.limit(limit).offset(offset).all()

    def get_by_id(self, id: UUID) -> Optional[T]:
        query = self.db.query(self.model).filter(self.model.id == id)
        if hasattr(self.model, 'tenant_id') and self.tenant_id:
            query = query.filter(self.model.tenant_id == self.tenant_id)
        if hasattr(self.model, 'deleted_at'):
            query = query.filter(self.model.deleted_at == None)
        return query.first()

    def create(self, obj: T) -> T:
        if hasattr(obj, 'tenant_id') and self.tenant_id:
            obj.tenant_id = self.tenant_id
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj
