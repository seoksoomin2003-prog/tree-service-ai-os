from fastapi import Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordBearer
import jwt
from pydantic import ValidationError
from sqlalchemy.orm import Session
from app.core import security
from app.core.config import settings
from app.db.session import get_db, set_tenant_context, system_scope
from app.models.domain import User, UserSession, Tenant
from uuid import UUID
import datetime
from typing import Optional

from app.middleware.tenant import get_tenant_id

class OAuth2PasswordBearerWithCookie(OAuth2PasswordBearer):
    async def __call__(self, request: Request) -> Optional[str]:
        # Try cookie first
        token = request.cookies.get("access_token")
        if token:
            return token
            
        # Try authorization header
        auth_header = request.headers.get("authorization")
        if auth_header and auth_header.startswith("Bearer "):
            return auth_header.split(" ", 1)[1]
            
        if self.auto_error:
            try:
                return await super().__call__(request)
            except Exception:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Not authenticated",
                    headers={"WWW-Authenticate": "Bearer"},
                )
        return None

oauth2_scheme = OAuth2PasswordBearerWithCookie(tokenUrl=f"{settings.API_V1_STR}/login", auto_error=True)

def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
    token: str = Depends(oauth2_scheme),
    tenant_id: UUID = Depends(get_tenant_id)
) -> User:
    if getattr(request.state, "current_user", None):
        return request.state.current_user

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Reuse decoded jwt payload from request.state if available
    payload = getattr(request.state, "jwt_payload", None)
    if not payload:
        try:
            payload = security.decode_access_token(token)
            request.state.jwt_payload = payload
        except (jwt.PyJWTError, ValidationError):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Could not validate credentials",
            )

    user_id: str = payload.get("sub", "")
    session_id: Optional[str] = payload.get("session_id")

    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
        )

    # Who the caller is has to be established before any tenant scope exists.
    with system_scope(db):
        user = db.query(User).filter(User.id == UUID(user_id), User.deleted_at.is_(None)).first()
        if not user:
            raise HTTPException(status_code=401, detail="User not found or credentials invalid")
        
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is inactive"
            )
        
        # Validate session revocation if session_id is embedded in the token
        session_obj = None
        if session_id:
            try:
                session_uuid = UUID(str(session_id))
                session_obj = db.query(UserSession).filter(UserSession.id == session_uuid).first()
                now = datetime.datetime.now(datetime.timezone.utc)
                if not session_obj or not session_obj.is_active or session_obj.expires_at < now:
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Session has been revoked or expired",
                        headers={"WWW-Authenticate": "Bearer"},
                    )
            except (ValueError, TypeError):
                # If session_id is not a valid UUID format, skip UserSession lookup gracefully
                pass

        # Database relationship validation: User -> Tenant -> Workspace
        tenant = db.query(Tenant).filter(Tenant.id == user.tenant_id, Tenant.deleted_at.is_(None)).first()
        if not tenant:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Tenant associated with user does not exist or has been deleted"
            )

    if str(user.tenant_id) != str(tenant_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="User does not have access to this tenant context"
        )
        
    # Populate request.state with core objects
    request.state.current_user = user
    request.state.current_tenant = tenant
    request.state.current_workspace = tenant
    request.state.authenticated_session = session_obj
    request.state.tenant_id = tenant.id

    # From here on the database itself only shows this tenant's rows.
    set_tenant_context(db, tenant.id)

    return user

class RoleChecker:
    def __init__(self, allowed_roles: list[str]):
        self.allowed_roles = allowed_roles

    def __call__(self, current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in self.allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Operation not permitted for this user role."
            )
        return current_user
