import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from app.main import app
from app.models.domain import Tenant, User, ImageMetadata
from app.db.session import SessionLocal
from uuid import uuid4
from PIL import Image
from io import BytesIO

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
def auth_headers():
    db = SessionLocal()
    clean_db(db)
    tenant = Tenant(name="Upload Test Tenant", subdomain=f"upload-{uuid4()}", status="active")
    db.add(tenant)
    db.commit()
    db.refresh(tenant)

    user = User(
        tenant_id=tenant.id,
        email=f"user-{uuid4()}@example.com",
        hashed_password="password_hash",
        role="Admin",
        is_active=True
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # Generate token
    from app.core import security
    token = security.create_access_token(subject=user.id, tenant_id=str(tenant.id))
    db.close()

    return {
        "Authorization": f"Bearer {token}",
        "X-Tenant-ID": str(tenant.id)
    }

def test_upload_rejects_large_file(auth_headers):
    # Construct a file > 5MB
    large_data = b"0" * (5 * 1024 * 1024 + 100)
    files = {"file": ("test.png", large_data, "image/png")}
    
    response = client.post("/api/v1/storage/upload", headers=auth_headers, files=files)
    assert response.status_code == 400
    assert "exceeds" in response.json()["detail"]

def test_upload_rejects_disallowed_extension(auth_headers):
    # Valid PNG magic bytes, but invalid extension .exe
    invalid_data = b"\x89PNG\r\n\x1a\n" + b"0" * 100
    files = {"file": ("test.exe", invalid_data, "application/octet-stream")}
    
    response = client.post("/api/v1/storage/upload", headers=auth_headers, files=files)
    assert response.status_code == 400
    assert "extension" in response.json()["detail"]

def test_upload_rejects_spoofed_mime_magic(auth_headers):
    # Extension .png but text contents (invalid magic bytes)
    invalid_data = b"plain text message with no png signature"
    files = {"file": ("test.png", invalid_data, "image/png")}
    
    response = client.post("/api/v1/storage/upload", headers=auth_headers, files=files)
    assert response.status_code == 400
    assert "MIME type sniffing failed" in response.json()["detail"]

def test_upload_rejects_huge_dimensions(auth_headers):
    # Generate 5000x5000 PNG image
    img = Image.new("RGB", (5000, 5000), color="red")
    img_byte_arr = BytesIO()
    img.save(img_byte_arr, format="PNG")
    img_data = img_byte_arr.getvalue()
    
    files = {"file": ("test.png", img_data, "image/png")}
    response = client.post("/api/v1/storage/upload", headers=auth_headers, files=files)
    assert response.status_code == 400
    assert "dimensions" in response.json()["detail"]

def test_upload_rejects_malicious_virus_file(auth_headers):
    # Valid PNG magic but containing EICAR test string
    malicious_data = b"\x89PNG\r\n\x1a\n" + b"X5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"
    files = {"file": ("test.png", malicious_data, "image/png")}
    response = client.post("/api/v1/storage/upload", headers=auth_headers, files=files)
    assert response.status_code == 400
    assert "Malicious" in response.json()["detail"] or "antivirus" in response.json()["detail"]

@patch("app.api.endpoints.storage.storage_service")
def test_upload_succeeds_valid_file(mock_storage, auth_headers):
    from unittest.mock import AsyncMock
    mock_storage.upload_file = AsyncMock(return_value="tenant-uuid/test.png")
    
    # Generate 10x10 valid PNG image
    img = Image.new("RGB", (10, 10), color="blue")
    img_byte_arr = BytesIO()
    img.save(img_byte_arr, format="PNG")
    img_data = img_byte_arr.getvalue()
    
    files = {"file": ("test.png", img_data, "image/png")}
    response = client.post("/api/v1/storage/upload", headers=auth_headers, files=files)
    assert response.status_code == 200
    assert response.json()["file_name"] == "test.png"
