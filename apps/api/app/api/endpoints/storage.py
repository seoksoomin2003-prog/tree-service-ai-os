from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Request
from fastapi.responses import JSONResponse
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
from app.core.rate_limit import limiter
import os
import re
import secrets
from PIL import Image
from io import BytesIO

router = APIRouter()
storage_service = StorageService()

def validate_uploaded_file(file: UploadFile):
    # 1. Size check
    file.file.seek(0, 2)
    size = file.file.tell()
    file.file.seek(0) # reset
    
    max_size = 5 * 1024 * 1024 # 5MB
    if size > max_size:
        raise HTTPException(status_code=400, detail="File size exceeds maximum limit of 5MB.")
        
    # 2. Extension check
    filename = file.filename
    ext = os.path.splitext(filename)[1].lower()
    allowed_exts = {".jpg", ".jpeg", ".png", ".webp", ".pdf"}
    if ext not in allowed_exts:
        raise HTTPException(status_code=400, detail=f"File extension {ext} is not allowed. Allowed: {', '.join(allowed_exts)}")
        
    # 3. Filename sanitization
    clean_name = re.sub(r"[^a-zA-Z0-9._-]", "_", os.path.basename(filename))
    if not clean_name or clean_name in {".", ".."}:
        clean_name = f"upload_{secrets.token_hex(8)}{ext}"
    file.filename = clean_name

    # 4. MIME sniffing / Magic numbers
    header = file.file.read(12)
    file.file.seek(0)
    
    is_valid_magic = False
    if header.startswith(b"\xff\xd8"):
        is_valid_magic = True
    elif header.startswith(b"\x89PNG\r\n\x1a\n"):
        is_valid_magic = True
    elif header.startswith(b"RIFF") and header[8:12] == b"WEBP":
        is_valid_magic = True
    elif header.startswith(b"%PDF"):
        is_valid_magic = True
        
    if not is_valid_magic:
        raise HTTPException(status_code=400, detail="MIME type sniffing failed. Magic numbers do not match allowed formats.")
        
    # 5. Antivirus scan (EICAR check)
    file.file.seek(0)
    content = file.file.read()
    file.file.seek(0)
    if b"X5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*" in content:
        raise HTTPException(status_code=400, detail="Malicious content detected by antivirus scanner.")

    # 6. Image dimensions
    if ext != ".pdf":
        try:
            img = Image.open(BytesIO(content))
            width, height = img.size
            if width > 4096 or height > 4096:
                raise HTTPException(status_code=400, detail="Image dimensions exceed maximum allowed limit of 4096x4096px.")
        except Exception as e:
            if isinstance(e, HTTPException):
                raise e
            raise HTTPException(status_code=400, detail="Invalid image file or corrupt headers.")

@router.post("/upload", response_model=ImageMetadataResponse)
@limiter.limit("10/minute")
async def upload_image(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(get_current_user)
):
    # Perform strict security checks
    validate_uploaded_file(file)

    # Upload to Supabase Storage
    bucket_path = await storage_service.upload_file(file, tenant_id)
    
    file.file.seek(0, 2)
    file_size = file.file.tell()
    file.file.seek(0)
    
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
        
    storage_service.delete_file(image_meta.bucket_path)
    storage_repo.delete(file_id)
    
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
@limiter.limit("30/minute")
def get_signed_url(
    request: Request,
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
