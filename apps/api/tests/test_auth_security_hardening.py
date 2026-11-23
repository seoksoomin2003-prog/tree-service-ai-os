from fastapi.testclient import TestClient
from app.main import app
from app.models.domain import (
    Tenant, User, UserSession, PasswordHistory, AuditLog, AuthToken, BackupCode,
    Quote, Job, Client, Subscription, ImageMetadata, APIKey, WebhookEndpoint, CustomerNote
)
from app.db.session import SessionLocal
from app.core import security
from uuid import uuid4
import datetime

client = TestClient(app)

def clean_db(db):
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
    db.query(PasswordHistory).delete()
    db.query(APIKey).delete()
    db.query(WebhookEndpoint).delete()
    db.query(User).delete()
    db.query(Tenant).delete()
    db.commit()

def test_password_complexity():
    db = SessionLocal()
    clean_db(db)
    try:
        tenant = Tenant(name="Hardening Tenant", subdomain=f"hard-{uuid4()}", status="active")
        db.add(tenant)
        db.commit()
        db.refresh(tenant)

        # 1. Weak password registration should fail
        register_payload = {
            "business_name": "Hardening Corp",
            "owner_name": "Hardening Owner",
            "business_email": f"owner-{uuid4()}@example.com",
            "country": "Canada",
            "password": "weak"
        }
        res = client.post("/api/v1/register", json=register_payload)
        assert res.status_code == 400
        assert "Password must be at least 12 characters long" in res.text

        # 2. Strong password should succeed
        register_payload["business_email"] = f"owner-{uuid4()}@example.com"
        register_payload["password"] = "StrongPass!12345"
        res = client.post("/api/v1/register", json=register_payload)
        assert res.status_code == 201
    finally:
        clean_db(db)
        db.close()

def test_account_lockout():
    db = SessionLocal()
    clean_db(db)
    try:
        tenant = Tenant(name="Lockout Tenant", subdomain=f"lock-{uuid4()}", status="active")
        db.add(tenant)
        db.commit()
        db.refresh(tenant)

        email = f"user-{uuid4()}@example.com"
        user = User(
            tenant_id=tenant.id,
            email=email,
            hashed_password=security.get_password_hash("StrongPass!12345"),
            role="Admin",
            is_active=True,
            failed_login_attempts=0
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        # Fail login 5 times
        for _ in range(5):
            res = client.post("/api/v1/login", data={"username": email, "password": "WrongPassword!12"})
            assert res.status_code == 401

        # 6th attempt should be blocked due to lock
        res = client.post("/api/v1/login", data={"username": email, "password": "WrongPassword!12"})
        assert res.status_code == 401
        assert "Account is temporarily locked" in res.text or "locked" in res.text

        # The correct password should also be rejected while locked
        res = client.post("/api/v1/login", data={"username": email, "password": "StrongPass!12345"})
        assert res.status_code == 401
        assert "locked" in res.text
    finally:
        clean_db(db)
        db.close()

def test_cookie_authentication_and_refresh_rotation():
    db = SessionLocal()
    clean_db(db)
    try:
        tenant = Tenant(name="Session Tenant", subdomain=f"sess-{uuid4()}", status="active")
        db.add(tenant)
        db.commit()
        db.refresh(tenant)

        email = f"user-{uuid4()}@example.com"
        password = "StrongPass!12345"
        user = User(
            tenant_id=tenant.id,
            email=email,
            hashed_password=security.get_password_hash(password),
            role="Admin",
            is_active=True
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        # Login
        login_res = client.post("/api/v1/login", data={"username": email, "password": password})
        assert login_res.status_code == 200
        
        # Verify HttpOnly cookies are returned
        cookies = login_res.cookies
        assert "access_token" in cookies
        assert "refresh_token" in cookies

        # Refresh token rotation
        refresh_res = client.post("/api/v1/refresh", cookies={"refresh_token": cookies["refresh_token"]})
        assert refresh_res.status_code == 200
        new_cookies = refresh_res.cookies
        assert "access_token" in new_cookies
        assert "refresh_token" in new_cookies
        assert new_cookies["refresh_token"] != cookies["refresh_token"]

        # Reuse old refresh token (Token Reuse Detection)
        reuse_res = client.post("/api/v1/refresh", cookies={"refresh_token": cookies["refresh_token"]})
        assert reuse_res.status_code == 401
        assert "reuse" in reuse_res.text or "revoked" in reuse_res.text

    finally:
        clean_db(db)
        db.close()
