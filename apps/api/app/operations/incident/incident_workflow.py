from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.session import get_db, system_scope
from app.models.domain import User, UserSession, APIKey
from app.core.auth import get_current_user, RoleChecker
from app.core.config import settings
import secrets

router = APIRouter()


def require_admin(current_user: User = Depends(RoleChecker(["Owner", "Admin"]))) -> User:
    """Platform operators only.

    Every action in this module (maintenance mode, revoking all sessions and API
    keys, rotating the signing key) hits all tenants at once, so being the
    Owner or Admin of one workspace is not enough.
    """
    operators = {email.lower() for email in settings.PLATFORM_ADMIN_EMAILS}
    if (current_user.email or "").lower() not in operators or not current_user.email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Platform operator access required.",
        )
    return current_user

# Global memory state for Maintenance Mode
MAINTENANCE_MODE = False

@router.post("/maintenance")
def toggle_maintenance_mode(
    enable: bool,
    current_user: User = Depends(require_admin)
):
    global MAINTENANCE_MODE
    MAINTENANCE_MODE = enable
    action = "ENABLED" if enable else "DISABLED"
    return {"status": "success", "message": f"Maintenance mode has been {action}."}

@router.post("/revoke-sessions")
def revoke_all_sessions(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    try:
        # Set is_active = False for all sessions
        with system_scope(db):
            db.query(UserSession).update({"is_active": False})
            db.commit()
        return {"status": "success", "message": "All user sessions have been revoked."}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to revoke sessions: {str(e)}")

@router.post("/revoke-apikeys")
def revoke_all_apikeys(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    try:
        # Delete or disable all API keys
        with system_scope(db):
            db.query(APIKey).update({"is_active": False})
            db.commit()
        return {"status": "success", "message": "All API keys have been revoked."}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to revoke API keys: {str(e)}")

@router.post("/rotate-secret")
def rotate_jwt_secret(
    current_user: User = Depends(require_admin)
):
    # Generates a new random SECRET_KEY in memory
    new_secret = secrets.token_hex(32)
    settings.SECRET_KEY = new_secret
    return {"status": "success", "message": "JWT secret key rotated in-memory. All active sessions invalidated."}
