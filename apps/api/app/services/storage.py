import os
from typing import Optional, List
from fastapi import UploadFile, HTTPException
from supabase import create_client, Client
from app.core.config import settings
from uuid import UUID
import uuid

SUPPORTED_TYPES = ["image/jpeg", "image/jpg", "image/png", "image/webp"]
MAX_SIZE = 20 * 1024 * 1024  # 20 MB

class StorageService:
    def __init__(self):
        self.supabase: Client = create_client(settings.SUPABASE_URL, settings.SUPABASE_KEY)
        self.bucket_name = "arborai-tenant-storage"

    async def upload_file(self, file: UploadFile, tenant_id: UUID) -> str:
        if file.content_type not in SUPPORTED_TYPES:
            raise HTTPException(status_code=400, detail=f"Unsupported file type: {file.content_type}")
        
        file.file.seek(0, 2)
        size = file.file.tell()
        file.file.seek(0)
        
        if size > MAX_SIZE:
            raise HTTPException(status_code=400, detail="File too large. Maximum size is 20MB.")
        
        file_ext = file.filename.split(".")[-1]
        unique_filename = f"{uuid.uuid4()}.{file_ext}"
        bucket_path = f"{tenant_id}/{unique_filename}"
        
        file_bytes = await file.read()
        res = self.supabase.storage.from_(self.bucket_name).upload(bucket_path, file_bytes, {"content-type": file.content_type})
        
        return bucket_path

    @staticmethod
    def is_external_reference(value: str) -> bool:
        return value.startswith(("http://", "https://", "data:"))

    @staticmethod
    def owned_by_tenant(bucket_path: str, tenant_id) -> bool:
        """Uploads live under "<tenant_id>/<file>"; anything else is not this tenant's."""
        prefix = f"{tenant_id}/"
        rest = bucket_path[len(prefix):]
        return bucket_path.startswith(prefix) and bool(rest) and "/" not in rest and ".." not in rest

    def delete_file(self, bucket_path: str):
        res = self.supabase.storage.from_(self.bucket_name).remove([bucket_path])
        return res

    def get_signed_url(self, bucket_path: str, expires_in: int = 3600) -> str:
        res = self.supabase.storage.from_(self.bucket_name).create_signed_url(bucket_path, expires_in)
        if "signedURL" in res:
            return res["signedURL"]
        raise HTTPException(status_code=500, detail="Failed to generate signed URL")
