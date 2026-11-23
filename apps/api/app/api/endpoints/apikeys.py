from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.core.auth import get_current_user, RoleChecker
from app.models.domain import User, APIKey
from pydantic import BaseModel
import secrets
import hashlib

router = APIRouter()
require_admin = RoleChecker(["Owner", "Admin"])

class APIKeyCreate(BaseModel):
    name: str

@router.get("/")
def get_api_keys(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
    limit: int = 100,
    offset: int = 0
):
    if limit > 100 or limit <= 0:
        limit = 100
    if offset < 0:
        offset = 0
    keys = db.query(APIKey).filter(APIKey.tenant_id == current_user.tenant_id).limit(limit).offset(offset).all()
    return [{"id": str(k.id), "name": k.name, "is_active": k.is_active, "last_used_at": k.last_used_at, "created_at": k.created_at} for k in keys]

@router.post("/")
def create_api_key(
    data: APIKeyCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    raw_key = f"sk_{secrets.token_urlsafe(32)}"
    key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
    
    new_key = APIKey(
        tenant_id=current_user.tenant_id,
        name=data.name,
        key_hash=key_hash
    )
    db.add(new_key)
    db.commit()
    db.refresh(new_key)
    
    return {
        "id": str(new_key.id),
        "name": new_key.name,
        "key": raw_key, # Only shown once
        "message": "Please copy this key now. It will not be shown again."
    }

@router.delete("/{key_id}")
def delete_api_key(
    key_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    key = db.query(APIKey).filter(APIKey.id == key_id, APIKey.tenant_id == current_user.tenant_id).first()
    if not key:
        raise HTTPException(status_code=404, detail="API Key not found")
    
    db.delete(key)
    db.commit()
    return {"status": "success"}
