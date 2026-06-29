from fastapi.testclient import TestClient
from app.main import app
from uuid import uuid4

client = TestClient(app)

def test_read_jobs_missing_tenant():
    response = client.get("/api/v1/jobs/")
    assert response.status_code == 400
    assert "Tenant context missing" in response.json()["detail"]

def test_read_jobs_invalid_tenant_format():
    response = client.get("/api/v1/jobs/", headers={"X-Tenant-ID": "non-uuid-string"})
    assert response.status_code == 400
    assert "Invalid Tenant ID format" in response.json()["detail"]

def test_read_jobs_unauthorized():
    tenant_id = str(uuid4())
    response = client.get("/api/v1/jobs/", headers={"X-Tenant-ID": tenant_id})
    # Should expect 401 because authorization token is missing from header
    assert response.status_code == 401
