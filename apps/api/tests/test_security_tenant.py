from fastapi.testclient import TestClient
from app.main import app
from app.models.domain import (
    Tenant, User, Job, Client, AuditLog, Quote, Subscription, ImageMetadata,
    AuthToken, BackupCode, UserSession, APIKey, WebhookEndpoint, CustomerNote
)
from app.db.session import SessionLocal
from app.core import security
from uuid import uuid4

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
    db.query(APIKey).delete()
    db.query(WebhookEndpoint).delete()
    db.query(User).delete()
    db.query(Tenant).delete()
    db.commit()

def test_cross_tenant_access_blocked():
    db = SessionLocal()
    clean_db(db)
    
    tenant_a = None
    tenant_b = None
    user_a = None
    try:
        # Create Tenant A
        tenant_a = Tenant(name="Tenant A", subdomain=f"tenant-a-{uuid4()}", status="active")
        db.add(tenant_a)
        db.commit()
        db.refresh(tenant_a)
        
        user_a = User(
            tenant_id=tenant_a.id,
            email=f"usera_{uuid4()}@example.com",
            hashed_password=security.get_password_hash("password"),
            role="Admin"
        )
        db.add(user_a)
        db.commit()
        db.refresh(user_a)

        # Create Tenant B
        tenant_b = Tenant(name="Tenant B", subdomain=f"tenant-b-{uuid4()}", status="active")
        db.add(tenant_b)
        db.commit()
        db.refresh(tenant_b)

        # Generate token for User A
        token_a = security.create_access_token(subject=user_a.id)

        # User A tries to access Tenant B's context via header
        headers = {
            "Authorization": f"Bearer {token_a}",
            "X-Tenant-ID": str(tenant_b.id)
        }

        response = client.get("/api/v1/jobs/", headers=headers)
        assert response.status_code == 403
        assert "User does not have access to this tenant context" in response.json()["detail"]

    finally:
        clean_db(db)
        db.close()

