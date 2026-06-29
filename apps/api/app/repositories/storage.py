from sqlalchemy.orm import Session
from app.repositories.base import BaseRepository
from app.models.domain import ImageMetadata
from uuid import UUID

class StorageRepository(BaseRepository[ImageMetadata]):
    def __init__(self, db: Session, tenant_id: UUID):
        super().__init__(ImageMetadata, db, tenant_id)
