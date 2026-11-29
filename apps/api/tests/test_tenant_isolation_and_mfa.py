"""Regression tests for tenant-isolation and MFA bypasses."""
import datetime
from uuid import uuid4

import jwt
import pyotp
import pytest
from fastapi.testclient import TestClient

from app.api.endpoints import company
from app.core import security
from app.core.config import settings
from app.db.session import SessionLocal
from app.main import app
from app.models.domain import AuthToken, Client, Job, Tenant, User
from tests.test_owasp_remediations import clean_db

client = TestClient(app)
PASSWORD = "StrongPassword!123"
# A token that is not an access token is refused either as unauthenticated or,
# when no tenant can be resolved from it, as a request without tenant context.
REJECTED = (400, 401, 403)


def bearer(user):
    token = security.create_access_token(subject=user.id, tenant_id=str(user.tenant_id))
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def world():
    db = SessionLocal()
    clean_db(db)
    data = {}
    for key in ("a", "b"):
        tenant = Tenant(name=f"Tenant {key}", subdomain=f"iso-{key}-{uuid4()}", status="active")
        db.add(tenant)
        db.commit()
        admin = User(tenant_id=tenant.id, email=f"admin-{key}-{uuid4()}@example.com",
                     hashed_password=security.get_password_hash(PASSWORD), role="Admin",
                     is_active=True, email_verified=True)
        tech = User(tenant_id=tenant.id, email=f"tech-{key}-{uuid4()}@example.com",
                    hashed_password=security.get_password_hash(PASSWORD), role="Technician", is_active=True)
        customer = Client(tenant_id=tenant.id, name=f"Customer {key}", email=f"c-{key}@example.com")
        db.add_all([admin, tech, customer])
        db.commit()
        job = Job(tenant_id=tenant.id, client_id=customer.id, title=f"Job {key}", status="scheduled")
        db.add(job)
        db.commit()
        for obj in (tenant, admin, tech, customer, job):
            db.refresh(obj)
            db.expunge(obj)
        data[key] = {"tenant": tenant, "admin": admin, "tech": tech, "customer": customer, "job": job}
    db.close()
    client.cookies.clear()
    settings.PLATFORM_ADMIN_EMAILS = []
    return data


def enable_mfa(user):
    secret = pyotp.random_base32()
    db = SessionLocal()
    row = db.query(User).filter(User.id == user.id).first()
    row.mfa_enabled, row.mfa_secret = True, secret
    db.commit()
    db.close()
    return secret


def login(user):
    return client.post("/api/v1/login", data={"username": user.email, "password": PASSWORD})


# ---- MFA ----

def test_mfa_challenge_token_is_not_an_access_token(world):
    admin = world["a"]["admin"]
    enable_mfa(admin)
    res = login(admin)
    assert res.json()["status"] == "mfa_required"
    client.cookies.clear()
    headers = {"Authorization": f"Bearer {res.json()['mfa_token']}"}
    assert client.get("/api/v1/users/me", headers=headers).status_code in REJECTED
    assert client.get("/api/v1/customers/", headers=headers).status_code in REJECTED


def test_invite_token_is_not_an_access_token(world):
    admin = world["a"]["admin"]
    token = jwt.encode(
        {"sub": str(admin.id), "type": "invite",
         "exp": datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=1)},
        settings.SECRET_KEY, algorithm=security.ALGORITHM)
    headers = {"Authorization": f"Bearer {token}", "X-Tenant-ID": str(admin.tenant_id)}
    assert client.get("/api/v1/users/me", headers=headers).status_code in REJECTED


def test_untyped_token_is_rejected(world):
    admin = world["a"]["admin"]
    token = jwt.encode(
        {"sub": str(admin.id), "tenant_id": str(admin.tenant_id),
         "exp": datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=5)},
        settings.SECRET_KEY, algorithm=security.ALGORITHM)
    assert client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"}).status_code in REJECTED


def test_password_step_does_not_reset_mfa_failure_counter(world):
    admin = world["a"]["admin"]
    enable_mfa(admin)
    mfa_token = login(admin).json()["mfa_token"]
    for _ in range(2):
        assert client.post("/api/v1/login/mfa", json={"mfa_token": mfa_token, "code": "000000"}).status_code == 400
    login(admin)  # correct password again
    db = SessionLocal()
    attempts = db.query(User).filter(User.id == admin.id).first().failed_login_attempts
    db.close()
    assert attempts == 2


def test_mfa_success_still_clears_counter_and_logs_in(world):
    admin = world["a"]["admin"]
    secret = enable_mfa(admin)
    mfa_token = login(admin).json()["mfa_token"]
    client.post("/api/v1/login/mfa", json={"mfa_token": mfa_token, "code": "000000"})
    res = client.post("/api/v1/login/mfa", json={"mfa_token": mfa_token, "code": pyotp.TOTP(secret).now()})
    assert res.status_code == 200 and res.json()["access_token"]
    client.cookies.clear()
    headers = {"Authorization": f"Bearer {res.json()['access_token']}"}
    assert client.get("/api/v1/users/me", headers=headers).status_code == 200
    db = SessionLocal()
    assert db.query(User).filter(User.id == admin.id).first().failed_login_attempts == 0
    db.close()


def test_email_verification_link_does_not_skip_mfa(world):
    admin = world["a"]["admin"]
    enable_mfa(admin)
    db = SessionLocal()
    db.add(AuthToken(user_id=admin.id, token="verify-token-1", token_type="email_verification",
                     expires_at=datetime.datetime.utcnow() + datetime.timedelta(hours=1)))
    db.commit()
    db.close()
    res = client.get("/api/v1/verify-email", params={"token": "verify-token-1"})
    assert res.status_code == 200
    assert res.json()["status"] == "mfa_required" and res.json()["access_token"] == ""
    assert "access_token" not in res.cookies and "refresh_token" not in res.cookies


def test_mfa_verify_cannot_mint_more_backup_codes_once_enabled(world):
    admin = world["a"]["admin"]
    secret = enable_mfa(admin)
    res = client.post("/api/v1/mfa/verify", json={"code": pyotp.TOTP(secret).now()}, headers=bearer(admin))
    assert res.status_code == 400


# ---- tenant isolation ----

def test_job_cannot_reference_another_tenants_customer(world):
    a, b = world["a"], world["b"]
    res = client.post("/api/v1/jobs/", headers=bearer(a["admin"]),
                      json={"title": "probe", "client_id": str(b["customer"].id)})
    assert res.status_code == 404
    res = client.post("/api/v1/jobs/launch-ai-job", headers=bearer(a["admin"]), json={
        "species": "Oak", "location": "x", "base_cost": 1, "hazard_premium": 1,
        "total_estimated": 2, "risk_score": 5, "client_id": str(b["customer"].id)})
    assert res.status_code == 404
    res = client.post("/api/v1/jobs/", headers=bearer(a["admin"]),
                      json={"title": "own", "client_id": str(a["customer"].id)})
    assert res.status_code == 201


def test_quote_cannot_reference_another_tenants_job(world):
    a, b = world["a"], world["b"]
    body = {"base_cost": 1, "hazard_premium": 1, "total_estimated": 2, "status": "draft"}
    res = client.post("/api/v1/quotes/", headers=bearer(a["admin"]), json={**body, "job_id": str(b["job"].id)})
    assert res.status_code == 404
    res = client.post("/api/v1/quotes/", headers=bearer(a["admin"]), json={**body, "job_id": str(a["job"].id)})
    assert res.status_code == 201


def test_email_cannot_be_changed_to_another_accounts_email(world):
    a, b = world["a"], world["b"]
    res = client.put("/api/v1/users/me", headers=bearer(b["admin"]), json={"email": a["admin"].email.upper()})
    assert res.status_code == 400
    res = client.put("/api/v1/users/me", headers=bearer(b["admin"]), json={"email": "not-an-email"})
    assert res.status_code == 400
    res = client.put("/api/v1/users/me", headers=bearer(b["admin"]), json={"email": f"new-{uuid4()}@example.com"})
    assert res.status_code == 200


def test_logo_cannot_point_into_another_tenants_storage(world, monkeypatch):
    a, b = world["a"], world["b"]
    signed = []
    monkeypatch.setattr(company.storage_service, "get_signed_url",
                        lambda path, *args, **kwargs: signed.append(path) or f"https://signed/{path}")
    foreign = f"{a['tenant'].id}/secret.jpg"
    res = client.put("/api/v1/company/", headers=bearer(b["admin"]), json={"logo_url": foreign})
    assert res.status_code == 400
    # Even if such a value is already stored, it must not be signed.
    db = SessionLocal()
    db.query(Tenant).filter(Tenant.id == b["tenant"].id).update({"logo_url": foreign})
    db.commit()
    db.close()
    res = client.get("/api/v1/company/", headers=bearer(b["admin"]))
    assert res.status_code == 200 and res.json()["logo_url"] is None and signed == []
    own = f"{b['tenant'].id}/logo.png"
    assert client.put("/api/v1/company/", headers=bearer(b["admin"]), json={"logo_url": own}).status_code == 200
    assert client.get("/api/v1/company/", headers=bearer(b["admin"])).json()["logo_url"] == f"https://signed/{own}"


def test_company_endpoint_requires_login_and_signs_nothing_for_strangers(world, monkeypatch):
    signed = []
    monkeypatch.setattr(company.storage_service, "get_signed_url",
                        lambda path, *args, **kwargs: signed.append(path) or "https://signed")
    res = client.get("/api/v1/company/", params={"logo_value": f"{world['a']['tenant'].id}/secret.jpg"})
    assert res.status_code == 401 and signed == []


def test_technician_cannot_rewrite_workspace_settings(world):
    res = client.put("/api/v1/onboarding/", headers=bearer(world["a"]["tech"]), json={})
    assert res.status_code == 403


def test_incident_api_is_closed_to_workspace_admins(world):
    b = world["b"]
    res = client.post("/api/v1/incident/maintenance?enable=true", headers=bearer(b["admin"]))
    assert res.status_code == 403
    assert client.post("/api/v1/incident/revoke-sessions", headers=bearer(b["admin"])).status_code == 403
    assert client.post("/api/v1/incident/rotate-secret", headers=bearer(b["admin"])).status_code == 403
    assert client.get("/api/v1/users/me", headers=bearer(world["a"]["admin"])).status_code == 200
    settings.PLATFORM_ADMIN_EMAILS = [b["admin"].email]
    try:
        assert client.post("/api/v1/incident/maintenance?enable=false", headers=bearer(b["admin"])).status_code == 200
    finally:
        settings.PLATFORM_ADMIN_EMAILS = []


def test_no_default_tenant_outside_development(world, monkeypatch):
    db = SessionLocal()
    db.add(Tenant(name="Apex", subdomain="apex", status="active"))
    db.commit()
    db.close()
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    res = client.get("/api/v1/billing/subscription", headers={"Authorization": "Bearer not-a-token"})
    assert res.status_code == 400 and "Tenant context missing" in res.json()["detail"]
