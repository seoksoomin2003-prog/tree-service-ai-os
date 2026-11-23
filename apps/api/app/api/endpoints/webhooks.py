from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.core.auth import get_current_user, RoleChecker
from app.core.security import validate_public_url
from app.models.domain import User, WebhookEndpoint
from pydantic import BaseModel
from typing import List
import secrets

router = APIRouter()
require_admin = RoleChecker(["Owner", "Admin"])

class WebhookCreate(BaseModel):
    url: str
    events: List[str]

@router.get("/")
def get_webhooks(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    hooks = db.query(WebhookEndpoint).filter(WebhookEndpoint.tenant_id == current_user.tenant_id).all()
    return [{"id": str(h.id), "url": h.url, "events": h.events, "is_active": h.is_active, "created_at": h.created_at} for h in hooks]

@router.post("/")
def create_webhook(
    data: WebhookCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    validate_public_url(data.url)
    secret = f"whsec_{secrets.token_hex(16)}"
    
    new_hook = WebhookEndpoint(
        tenant_id=current_user.tenant_id,
        url=data.url,
        events=data.events,
        secret=secret
    )
    db.add(new_hook)
    db.commit()
    db.refresh(new_hook)
    
    return {
        "id": str(new_hook.id),
        "url": new_hook.url,
        "events": new_hook.events,
        "secret": secret
    }

@router.delete("/{hook_id}")
def delete_webhook(
    hook_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    hook = db.query(WebhookEndpoint).filter(WebhookEndpoint.id == hook_id, WebhookEndpoint.tenant_id == current_user.tenant_id).first()
    if not hook:
        raise HTTPException(status_code=404, detail="Webhook not found")
    
    db.delete(hook)
    db.commit()
    return {"status": "success"}
