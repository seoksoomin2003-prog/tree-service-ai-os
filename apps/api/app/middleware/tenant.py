from fastapi import Request, HTTPException, Header
from typing import Optional
from uuid import UUID
import jwt

from app.core.config import settings
from app.core.security import ALGORITHM

def get_tenant_id(
    request: Request,
    x_tenant_id: Optional[str] = Header(None)
) -> UUID:
    tenant_id = x_tenant_id

    if not tenant_id:
        auth_header = request.headers.get("authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header.split(" ", 1)[1]
            try:
                payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
                tenant_id = payload.get("tenant_id")
            except jwt.PyJWTError:
                tenant_id = None
    
    # Try resolving subdomain context
    if not tenant_id:
        host = request.headers.get("host", "")
        parts = host.split(".")
        if len(parts) > 2:
            tenant_id = parts[0]
            
    if not tenant_id:
        raise HTTPException(
            status_code=400,
            detail="Tenant context missing. Provide an authenticated session or use a valid tenant subdomain."
        )
        
    try:
        return UUID(tenant_id)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid tenant context."
        )
