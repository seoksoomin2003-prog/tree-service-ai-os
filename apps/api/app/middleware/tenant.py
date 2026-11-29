from fastapi import Request, HTTPException, Header
from typing import Optional
from uuid import UUID
import jwt

from app.core.config import settings
from app.core.security import ALGORITHM, decode_access_token
from app.db.session import SessionLocal
from app.models.domain import Tenant

def is_valid_uuid(val: str) -> bool:
    try:
        UUID(val)
        return True
    except (ValueError, TypeError):
        return False

def get_tenant_id(
    request: Request,
    x_tenant_id: Optional[str] = Header(None)
) -> UUID:
    # 0. Check if already resolved in request.state
    if getattr(request.state, "tenant_id", None):
        return request.state.tenant_id
    if getattr(request.state, "current_tenant", None):
        t_id = request.state.current_tenant.id
        request.state.tenant_id = t_id
        return t_id

    tenant_id_str = None

    # Priority 1: HttpOnly access_token cookie
    token = request.cookies.get("access_token")

    # Priority 2: Authorization Bearer header
    if not token:
        auth_header = request.headers.get("authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header.split(" ", 1)[1]

    if token:
        try:
            payload = decode_access_token(token)
            tenant_id_str = payload.get("tenant_id")
            request.state.jwt_payload = payload
        except jwt.PyJWTError:
            tenant_id_str = None

    # Priority 3: Internal X-Tenant-ID header (internal/service requests only)
    if not tenant_id_str and x_tenant_id:
        tenant_id_str = x_tenant_id

    # Priority 4: Tenant subdomain (fallback where applicable)
    if not tenant_id_str:
        host = request.headers.get("host", "")
        parts = host.split(".")
        if len(parts) >= 2 and ("localhost" in parts[1] or "127.0.0.1" in parts[1] or "api" in parts[1]):
            tenant_id_str = parts[0]
        elif len(parts) > 2:
            tenant_id_str = parts[0]

    # Resolve subdomain string to UUID if necessary
    if tenant_id_str and not is_valid_uuid(tenant_id_str):
        db = SessionLocal()
        try:
            tenant = db.query(Tenant).filter(Tenant.subdomain == tenant_id_str, Tenant.deleted_at.is_(None)).first()
            if tenant:
                tenant_id_str = str(tenant.id)
            else:
                if x_tenant_id:
                    raise HTTPException(
                        status_code=400,
                        detail="Invalid Tenant ID format"
                    )
                tenant_id_str = None
        finally:
            db.close()

    if not tenant_id_str and settings.ENVIRONMENT in ("development", "test"):
        # Fallback to default 'apex' tenant in development if exists
        db = SessionLocal()
        try:
            tenant = db.query(Tenant).filter(Tenant.subdomain == "apex", Tenant.deleted_at.is_(None)).first()
            if tenant:
                tenant_id_str = str(tenant.id)
        finally:
            db.close()

    if not tenant_id_str:
        raise HTTPException(
            status_code=400,
            detail="Tenant context missing. Provide an authenticated session or use a valid tenant subdomain."
        )

    try:
        res_uuid = UUID(str(tenant_id_str))
        request.state.tenant_id = res_uuid
        return res_uuid
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid Tenant ID format"
        )
