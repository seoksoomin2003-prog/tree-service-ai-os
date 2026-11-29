import pytest
import os
import subprocess
import httpx
from fastapi.testclient import TestClient
from app.main import app
from app.models.domain import Tenant, User, UserSession, APIKey, Job, Client
from app.db.session import SessionLocal
from app.core import security
from app.core.config import settings
from uuid import uuid4

client = TestClient(app)

def clean_db(db):
    from app.models.domain import Quote, Job, CustomerNote, Client, Subscription, ImageMetadata, AuditLog, AuthToken, BackupCode, UserSession, APIKey, WebhookEndpoint, PasswordHistory, User, Tenant
    db.query(Quote).delete()
    db.query(Job).delete()
    db.query(CustomerNote).delete()
    db.query(Client).delete()
    db.query(Subscription).delete()
    db.query(ImageMetadata).delete()
    db.query(AuditLog).delete()
    db.query(AuthToken).delete()
    db.query(BackupCode).delete()
    db.query(UserSession).delete()
    db.query(APIKey).delete()
    db.query(WebhookEndpoint).delete()
    db.query(PasswordHistory).delete()
    db.query(User).delete()
    db.query(Tenant).delete()
    db.commit()

@pytest.fixture
def ops_setup():
    db = SessionLocal()
    clean_db(db)
    tenant = Tenant(name="Ops Tenant", subdomain=f"ops-{uuid4()}", status="active")
    db.add(tenant)
    db.commit()
    db.refresh(tenant)

    admin = User(
        tenant_id=tenant.id,
        email="ops-admin@example.com",
        hashed_password=security.get_password_hash("StrongPassword!123"),
        role="Admin",
        is_active=True,
        email_verified=True
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    # The incident API is limited to platform operators.
    settings.PLATFORM_ADMIN_EMAILS = ["ops-admin@example.com"]

    admin_token = security.create_access_token(subject=admin.id, tenant_id=str(tenant.id))
    db.close()
    
    return {
        "admin_headers": {"Authorization": f"Bearer {admin_token}"},
        "admin_id": admin.id,
        "tenant_id": tenant.id
    }

def test_health_and_readiness():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}

    res = client.get("/ready")
    assert res.status_code == 200
    assert res.json()["status"] == "ready"
    assert isinstance(res.json()["rls_enforced"], bool)

def test_metrics_telemetry():
    res = client.get("/api/v1/metrics")
    assert res.status_code == 200
    assert "http_requests_total" in res.text

def test_maintenance_mode_middleware(ops_setup):
    headers = ops_setup["admin_headers"]
    
    # 1. Enable Maintenance Mode
    res = client.post("/api/v1/incident/maintenance?enable=true", headers=headers)
    assert res.status_code == 200
    
    # 2. Verify requests are blocked with 503
    res_blocked = client.get("/api/v1/quotes/", headers=headers)
    assert res_blocked.status_code == 503
    assert "maintenance mode" in res_blocked.json()["detail"].lower()

    # 3. Excluded routes should still work
    res_health = client.get("/health")
    assert res_health.status_code == 200

    # 4. Disable Maintenance Mode
    res = client.post("/api/v1/incident/maintenance?enable=false", headers=headers)
    assert res.status_code == 200

    res_ok = client.get("/api/v1/quotes/", headers=headers)
    assert res_ok.status_code == 200

def test_emergency_revocations(ops_setup):
    headers = ops_setup["admin_headers"]
    
    # 1. Create a dummy active session
    db = SessionLocal()
    import datetime
    session = UserSession(
        user_id=ops_setup["admin_id"],
        token="sessiontoken123",
        expires_at=datetime.datetime.utcnow() + datetime.timedelta(days=1),
        is_active=True
    )
    db.add(session)
    db.commit()
    db.close()

    # 2. Trigger revoke endpoint
    res = client.post("/api/v1/incident/revoke-sessions", headers=headers)
    assert res.status_code == 200

    # 3. Verify session is now inactive
    db = SessionLocal()
    sess = db.query(UserSession).filter(UserSession.token == "sessiontoken123").first()
    assert sess.is_active is False
    db.close()

def test_emergency_secret_rotation(ops_setup):
    headers = ops_setup["admin_headers"]
    
    # 1. Trigger rotate secret
    res = client.post("/api/v1/incident/rotate-secret", headers=headers)
    assert res.status_code == 200

    # 2. Trying to access endpoint with the old token headers should now fail with 403 Forbidden
    # since settings.SECRET_KEY has rotated and signature is invalid!
    headers_with_tenant = {
        "Authorization": headers["Authorization"],
        "X-Tenant-ID": str(ops_setup["tenant_id"])
    }
    res_unauth = client.get("/api/v1/quotes/", headers=headers_with_tenant)
    assert res_unauth.status_code == 403
