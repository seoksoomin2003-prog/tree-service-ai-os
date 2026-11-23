import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch
from app.main import app
from app.models.domain import Tenant, User, BackupCode, APIKey, WebhookEndpoint
from app.db.session import SessionLocal
from app.core import security
from app.core.config import settings
import pyotp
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
def test_setup():
    db = SessionLocal()
    clean_db(db)
    tenant = Tenant(name="Security Tenant", subdomain=f"sec-{uuid4()}", status="active")
    db.add(tenant)
    db.commit()
    db.refresh(tenant)

    # 1. Admin/Owner User
    admin = User(
        tenant_id=tenant.id,
        email=f"admin-{uuid4()}@example.com",
        hashed_password=security.get_password_hash("StrongPassword!123"),
        role="Admin",
        is_active=True
    )
    db.add(admin)

    # 2. Technician User
    tech = User(
        tenant_id=tenant.id,
        email=f"tech-{uuid4()}@example.com",
        hashed_password=security.get_password_hash("StrongPassword!123"),
        role="Technician",
        is_active=True
    )
    db.add(tech)
    
    db.commit()
    db.refresh(admin)
    db.refresh(tech)

    admin_token = security.create_access_token(subject=admin.id, tenant_id=str(tenant.id))
    tech_token = security.create_access_token(subject=tech.id, tenant_id=str(tenant.id))
    db.close()

    return {
        "tenant_id": tenant.id,
        "admin_id": admin.id,
        "tech_id": tech.id,
        "admin_headers": {
            "Authorization": f"Bearer {admin_token}",
            "X-Tenant-ID": str(tenant.id)
        },
        "tech_headers": {
            "Authorization": f"Bearer {tech_token}",
            "X-Tenant-ID": str(tenant.id)
        }
    }

def test_rbac_technician_blocked_endpoints(test_setup):
    headers = test_setup["tech_headers"]
    
    # 1. Blocked from API Keys
    res = client.get("/api/v1/settings/api-keys/", headers=headers)
    assert res.status_code == 403
    
    res = client.post("/api/v1/settings/api-keys/", headers=headers, json={"name": "testkey"})
    assert res.status_code == 403

    # 2. Blocked from Webhooks
    res = client.get("/api/v1/settings/webhooks/", headers=headers)
    assert res.status_code == 403
    
    res = client.post("/api/v1/settings/webhooks/", headers=headers, json={"url": "https://example.com/webhook", "events": ["job.completed"]})
    assert res.status_code == 403

    # 3. Blocked from Company Update
    res = client.put("/api/v1/company/", headers=headers, json={"name": "New Company Name"})
    assert res.status_code == 403

    # 4. Blocked from Customer modification
    res = client.post("/api/v1/customers/", headers=headers, json={"name": "Client", "email": "client@example.com"})
    assert res.status_code == 403

    res = client.delete(f"/api/v1/customers/{uuid4()}", headers=headers)
    assert res.status_code == 403

    # 5. Blocked from Quote modification
    res = client.post("/api/v1/quotes/", headers=headers, json={
        "job_id": str(uuid4()), "base_cost": 100, "hazard_premium": 10, "total_estimated": 110, "status": "draft"
    })
    assert res.status_code == 403

def test_technician_job_update_restrictions(test_setup):
    # Setup job
    db = SessionLocal()
    from app.models.domain import Client, Job
    client_obj = Client(tenant_id=test_setup["tenant_id"], name="Client", email="client@example.com")
    db.add(client_obj)
    db.commit()
    
    job = Job(
        tenant_id=test_setup["tenant_id"],
        client_id=client_obj.id,
        title="Trim Oak",
        status="scheduled",
        location="Backyard"
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    db.close()

    headers = test_setup["tech_headers"]
    
    # 1. Allowed update: status
    res = client.put(f"/api/v1/jobs/{job.id}", headers=headers, json={"status": "completed"})
    assert res.status_code == 200
    assert res.json()["status"] == "completed"

    # 2. Blocked update: location or scheduled_at
    res = client.put(f"/api/v1/jobs/{job.id}", headers=headers, json={"location": "Frontyard"})
    assert res.status_code == 403
    assert "Technicians" in res.json()["detail"]

def test_ssrf_webhook_validation(test_setup):
    headers = test_setup["admin_headers"]
    
    # 1. Try public URL (allowed)
    res = client.post("/api/v1/settings/webhooks/", headers=headers, json={
        "url": "https://example.com/webhook",
        "events": ["job.completed"]
    })
    assert res.status_code == 200

    # 2. Try private IP address URL (blocked)
    res = client.post("/api/v1/settings/webhooks/", headers=headers, json={
        "url": "http://127.0.0.1:4000/webhook",
        "events": ["job.completed"]
    })
    assert res.status_code == 400
    assert "forbidden" in res.json()["detail"]

    # 3. Try link-local (blocked)
    res = client.post("/api/v1/settings/webhooks/", headers=headers, json={
        "url": "http://169.254.169.254/latest/meta-data",
        "events": ["job.completed"]
    })
    assert res.status_code == 400

def test_mfa_login_flow(test_setup):
    db = SessionLocal()
    user = db.query(User).filter(User.id == test_setup["tech_id"]).first()
    
    # Enable MFA
    mfa_secret = pyotp.random_base32()
    user.mfa_secret = mfa_secret
    user.mfa_enabled = True
    db.commit()
    
    # Add a backup code
    bc = BackupCode(
        user_id=user.id,
        code_hash=security.get_password_hash("backup12"),
        used=False
    )
    db.add(bc)
    db.commit()
    
    user_email = user.email
    db.close()

    # 1. Login should return mfa_required challenge
    res = client.post("/api/v1/login", data={
        "username": user_email,
        "password": "StrongPassword!123"
    })
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "mfa_required"
    assert "mfa_token" in data
    mfa_token = data["mfa_token"]

    # 2. Complete login with correct TOTP code
    totp = pyotp.TOTP(mfa_secret)
    valid_code = totp.now()
    
    res = client.post("/api/v1/login/mfa", json={
        "mfa_token": mfa_token,
        "code": valid_code
    })
    assert res.status_code == 200
    assert "access_token" in res.json()

    # 3. Try again and complete using backup code
    res = client.post("/api/v1/login", data={
        "username": user_email,
        "password": "StrongPassword!123"
    })
    mfa_token = res.json()["mfa_token"]

    res = client.post("/api/v1/login/mfa", json={
        "mfa_token": mfa_token,
        "code": "backup12"
    })
    assert res.status_code == 200
    assert "access_token" in res.json()

    # 4. Verify backup code is now used (cannot be reused)
    res = client.post("/api/v1/login", data={
        "username": user_email,
        "password": "StrongPassword!123"
    })
    mfa_token = res.json()["mfa_token"]
    
    res = client.post("/api/v1/login/mfa", json={
        "mfa_token": mfa_token,
        "code": "backup12"
    })
    assert res.status_code == 400
    assert "Invalid verification code" in res.json()["detail"]

def test_interactive_docs_disabled_in_production():
    with patch.object(settings, "ENVIRONMENT", "production"):
        # Re-import main/app configuration to apply mock settings
        # FastAPI initializes routes on creation. If we fetch /docs on the current running app instance:
        # Since the container has settings.ENVIRONMENT default to "production", let's check:
        res = client.get("/docs")
        # FastAPI docs_url=None returns 404
        assert res.status_code == 404
        
        res = client.get("/redoc")
        assert res.status_code == 404
