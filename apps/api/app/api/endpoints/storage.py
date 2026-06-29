from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.middleware.tenant import get_tenant_id
from app.core.auth import get_current_user
from app.models.domain import User, ImageMetadata, AuditLog
from app.schemas.domain import ImageMetadataResponse
from app.services.storage import StorageService
from app.repositories.storage import StorageRepository
from app.repositories.audit import AuditLogRepository
from uuid import UUID

router = APIRouter()
storage_service = StorageService()

@router.post("/upload", response_model=ImageMetadataResponse)
async def upload_image(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(get_current_user)
):
    # Upload to Supabase Storage
    bucket_path = await storage_service.upload_file(file, tenant_id)
    
    file.file.seek(0, 2)
    file_size = file.file.tell()
    
    # Persist Metadata
    storage_repo = StorageRepository(db, tenant_id)
    image_meta = ImageMetadata(
        tenant_id=tenant_id,
        user_id=current_user.id,
        file_name=file.filename,
        file_type=file.content_type,
        file_size=file_size,
        bucket_path=bucket_path
    )
    saved_meta = storage_repo.create(image_meta)
    
    # Audit Log
    audit_repo = AuditLogRepository(db, tenant_id)
    audit_log = AuditLog(
        tenant_id=tenant_id,
        user_id=current_user.id,
        action="UPLOAD",
        target_table="image_metadata",
        details={"file_name": file.filename, "size": file_size, "bucket_path": bucket_path}
    )
    audit_repo.create(audit_log)
    
    return saved_meta

@router.delete("/{file_id}")
def delete_image(
    file_id: UUID,
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(get_current_user)
):
    storage_repo = StorageRepository(db, tenant_id)
    image_meta = storage_repo.get_by_id(file_id)
    if not image_meta:
        raise HTTPException(status_code=404, detail="File not found")
        
    # Delete from Supabase
    storage_service.delete_file(image_meta.bucket_path)
    
    # Delete Metadata
    storage_repo.delete(file_id)
    
    # Audit Log
    audit_repo = AuditLogRepository(db, tenant_id)
    audit_log = AuditLog(
        tenant_id=tenant_id,
        user_id=current_user.id,
        action="DELETE",
        target_table="image_metadata",
        details={"file_name": image_meta.file_name, "bucket_path": image_meta.bucket_path}
    )
    audit_repo.create(audit_log)
    
    return {"status": "deleted"}

@router.get("/{file_id}/signed-url")
def get_signed_url(
    file_id: UUID,
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(get_current_user)
):
    storage_repo = StorageRepository(db, tenant_id)
    image_meta = storage_repo.get_by_id(file_id)
    if not image_meta:
        raise HTTPException(status_code=404, detail="File not found")
        
    url = storage_service.get_signed_url(image_meta.bucket_path)
    
    # Audit Log
    audit_repo = AuditLogRepository(db, tenant_id)
    audit_log = AuditLog(
        tenant_id=tenant_id,
        user_id=current_user.id,
        action="SIGNED_URL",
        target_table="image_metadata",
        details={"file_name": image_meta.file_name, "bucket_path": image_meta.bucket_path}
    )
    audit_repo.create(audit_log)
    
    return {"signed_url": url}
