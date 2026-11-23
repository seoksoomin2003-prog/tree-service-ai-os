import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock, AsyncMock
from app.main import app
from app.models.domain import (
    Tenant, User, Job, Client, Quote, Subscription, ImageMetadata,
    AuditLog, AuthToken, BackupCode, UserSession, APIKey, WebhookEndpoint, CustomerNote
)
from app.db.session import SessionLocal
from app.core import security
from uuid import uuid4
import datetime

client = TestClient(app)

@pytest.fixture(scope="module")
def mock_external_services():
    # Patch stripe, storage service, and email service globally for this test
    with patch("app.services.billing.stripe") as mock_stripe, \
         patch("app.api.endpoints.storage.storage_service") as mock_storage, \
         patch("app.services.email.email_service.send_raw_email") as mock_send_email:
        
        # Configure Stripe mocks
        mock_stripe.checkout.Session.create.return_value = MagicMock(url="http://mock-stripe-checkout-url")
        mock_stripe.Customer.create.return_value = MagicMock(id="cus_stripe_mock_123")
        mock_stripe.billing_portal.Session.create.return_value = MagicMock(url="http://mock-stripe-portal-url")
        mock_stripe.Subscription.retrieve.return_value = {
            "items": {"data": [MagicMock(id="si_mock_123")]}
        }
        
        # Configure Storage mocks
        mock_storage.upload_file = AsyncMock(return_value="mock-tenant-id/mock-file.png")
        mock_storage.get_signed_url.return_value = "http://mock-signed-url"
        
        yield {
            "stripe": mock_stripe,
            "storage": mock_storage,
            "send_email": mock_send_email
        }

def test_all_e2e_journeys(mock_external_services):
    db = SessionLocal()
    
    # Clean up leftover test data from previous runs to ensure isolation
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
    # Delete users and tenants that are test-related (or delete all since it's a test environment)
    db.query(User).delete()
    db.query(Tenant).delete()
    db.commit()
    
    # Store dynamic IDs to pass between steps/journeys
    context = {}
    
    try:
        # ==========================================
        # Journey 1: Visitor -> Register -> Login -> Onboarding
        # ==========================================
        subdomain = f"test-subdomain-{uuid4()}"
        email = f"owner-{uuid4()}@example.com"
        password = "StrongPassword!123"
        business_name = "Arbor Test Company"
        
        # Register
        register_response = client.post("/api/v1/register", json={
            "business_name": business_name,
            "owner_name": "Test Owner",
            "business_email": email,
            "country": "Canada",
            "password": password
        })
        assert register_response.status_code == 201, register_response.text
        
        # Get user from DB
        db_user = db.query(User).filter(User.email == email).first()
        assert db_user is not None
        
        # Get verification token from DB
        auth_token = db.query(AuthToken).filter(
            AuthToken.user_id == db_user.id,
            AuthToken.token_type == 'email_verification'
        ).first()
        assert auth_token is not None
        
        # Verify Email
        verify_response = client.get(f"/api/v1/verify-email?token={auth_token.token}")
        assert verify_response.status_code == 200, verify_response.text
        verify_data = verify_response.json()
        
        # Login
        login_response = client.post("/api/v1/login", data={
            "username": email,
            "password": password
        })
        assert login_response.status_code == 200, login_response.text
        token_data = login_response.json()
        owner_token = token_data["access_token"]
        context["owner_token"] = owner_token
        
        # Resolve Tenant ID from DB to use in headers
        db_user = db.query(User).filter(User.email == email).first()
        assert db_user is not None
        tenant_id = db_user.tenant_id
        context["tenant_id"] = tenant_id
        context["owner_id"] = db_user.id
        
        # Onboarding: Check subscription status defaults to active/incomplete
        headers = {
            "Authorization": f"Bearer {owner_token}",
            "X-Tenant-ID": str(tenant_id)
        }
        
        # ==========================================
        # Journey 2: Owner -> Create Customer -> Create Quote
        # ==========================================
        # Create Customer (Client)
        customer_response = client.post("/api/v1/customers/", headers=headers, json={
            "name": "John Doe",
            "email": "johndoe@example.com",
            "phone": "555-0199",
            "address": "123 Forest Way"
        })
        assert customer_response.status_code == 201, customer_response.text
        client_data = customer_response.json()
        client_id = client_data["id"]
        context["client_id"] = client_id
        
        # Create Job first (Quotes depend on jobs)
        job_response = client.post("/api/v1/jobs/", headers=headers, json={
            "client_id": client_id,
            "title": "Oak Tree Pruning",
            "status": "scheduled",
            "location": "Frontyard",
            "checklists": ["Setup safety cones", "Prune lower branches"],
            "scheduled_at": str(datetime.datetime.now(datetime.timezone.utc))
        })
        assert job_response.status_code == 201, job_response.text
        job_data = job_response.json()
        job_id = job_data["id"]
        context["job_id"] = job_id
        
        # Create Quote
        quote_response = client.post("/api/v1/quotes/", headers=headers, json={
            "job_id": job_id,
            "base_cost": 500.0,
            "hazard_premium": 75.0,
            "total_estimated": 575.0,
            "status": "draft",
            "pdf_url": ""
        })
        assert quote_response.status_code == 201, quote_response.text
        quote_data = quote_response.json()
        quote_id = quote_data["id"]
        context["quote_id"] = quote_id
        
        # ==========================================
        # Journey 3: Quote -> Approval -> Job Conversion
        # ==========================================
        convert_response = client.post(f"/api/v1/quotes/{quote_id}/convert", headers=headers)
        assert convert_response.status_code == 200, convert_response.text
        converted_quote = convert_response.json()
        assert converted_quote["status"] == "approved"
        
        # Verify job is scheduled/converted
        check_job = client.get(f"/api/v1/jobs/{job_id}", headers=headers)
        assert check_job.status_code == 200
        assert check_job.json()["status"] == "scheduled"
        
        # ==========================================
        # Journey 4: Dispatcher -> Schedule Job
        # ==========================================
        new_schedule_time = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=2)
        schedule_response = client.put(f"/api/v1/jobs/{job_id}", headers=headers, json={
            "scheduled_at": str(new_schedule_time),
            "status": "scheduled"
        })
        assert schedule_response.status_code == 200, schedule_response.text
        
        # ==========================================
        # Journey 8: Owner -> Invite Technician
        # ==========================================
        tech_email = f"tech-{uuid4()}@example.com"
        invite_response = client.post("/api/v1/users/invite", headers=headers, json={
            "email": tech_email,
            "role": "Technician"
        })
        assert invite_response.status_code == 200, invite_response.text
        invite_data = invite_response.json()
        invite_token = invite_data["invite_token"]
        
        # ==========================================
        # Journey 9: Technician -> Accept Invitation
        # ==========================================
        tech_password = "techpassword123"
        accept_response = client.post("/api/v1/users/accept-invite", json={
            "token": invite_token,
            "password": tech_password
        })
        assert accept_response.status_code == 200, accept_response.text
        
        # Login as Technician
        tech_login_response = client.post("/api/v1/login", data={
            "username": tech_email,
            "password": tech_password
        })
        assert tech_login_response.status_code == 200, tech_login_response.text
        tech_token = tech_login_response.json()["access_token"]
        context["tech_token"] = tech_token
        
        tech_headers = {
            "Authorization": f"Bearer {tech_token}",
            "X-Tenant-ID": str(tenant_id)
        }
        
        # ==========================================
        # Journey 5: Technician -> Login -> View Job -> Upload Photos -> Complete Job
        # ==========================================
        # View Job
        tech_view_job = client.get(f"/api/v1/jobs/{job_id}", headers=tech_headers)
        assert tech_view_job.status_code == 200, tech_view_job.text
        
        # Upload Photos (simulate multipart/form-data with valid programmatically generated PNG)
        from PIL import Image
        from io import BytesIO
        img = Image.new("RGB", (10, 10), color="blue")
        img_byte_arr = BytesIO()
        img.save(img_byte_arr, format="PNG")
        valid_png = img_byte_arr.getvalue()
        files = {"file": ("test_image.png", valid_png, "image/png")}
        upload_response = client.post("/api/v1/storage/upload", headers=tech_headers, files=files)
        assert upload_response.status_code == 200, upload_response.text
        assert "bucket_path" in upload_response.json()
        
        # Complete Job
        complete_response = client.put(f"/api/v1/jobs/{job_id}", headers=tech_headers, json={
            "status": "completed"
        })
        assert complete_response.status_code == 200, complete_response.text
        assert complete_response.json()["status"] == "completed"
        
        # ==========================================
        # Journey 6: Owner -> Subscribe to Starter Plan
        # ==========================================
        checkout_response = client.post("/api/v1/billing/checkout-session", headers=headers, json={
            "plan_id": "starter",
            "success_url": "http://success",
            "cancel_url": "http://cancel"
        })
        assert checkout_response.status_code == 200, checkout_response.text
        assert "url" in checkout_response.json()
        
        # Simulate Stripe Webhook to complete subscription signup
        # Lookup Stripe Customer ID from subscription DB
        db_sub = db.query(Subscription).filter(Subscription.tenant_id == tenant_id).first()
        assert db_sub is not None
        stripe_customer_id = db_sub.stripe_customer_id
        
        webhook_sig = "whsec_mock_sig"
        webhook_headers = {"stripe-signature": webhook_sig}
        
        # Construct raw mock event that handler expects
        event = {
            "type": "customer.subscription.updated",
            "data": {
                "object": {
                    "customer": stripe_customer_id,
                    "status": "active",
                    "id": "sub_test_starter_123",
                    "current_period_end": int(datetime.datetime.utcnow().timestamp()) + 3600*24*30
                }
            }
        }
        
        # Mock Stripe's Webhook construct_event to return our fake event
        with patch("stripe.Webhook.construct_event", return_value=event):
            webhook_response = client.post("/api/v1/billing/webhook", headers=webhook_headers, json=event)
            assert webhook_response.status_code == 200, webhook_response.text
            
        # Verify sub active in db
        db.refresh(db_sub)
        assert db_sub.status == "active"
        assert db_sub.plan_id == "starter"
        
        # ==========================================
        # Journey 7: Owner -> Upgrade to Growth Plan
        # ==========================================
        upgrade_response = client.post("/api/v1/billing/subscription/change", headers=headers, json={
            "plan_id": "growth"
        })
        assert upgrade_response.status_code == 200, upgrade_response.text
        assert upgrade_response.json()["new_plan"] == "growth"
        
        # Verify upgraded in db
        db.refresh(db_sub)
        assert db_sub.plan_id == "growth"
        
        # ==========================================
        # Journey 10: Tenant Isolation Verification
        # ==========================================
        email_b = f"owner-b-{uuid4()}@example.com"
        register_b = client.post("/api/v1/register", json={
            "business_name": "Tenant B Company",
            "owner_name": "Owner B",
            "business_email": email_b,
            "country": "Canada",
            "password": password
        })
        assert register_b.status_code == 201
        
        # Get user B from DB
        db_user_b = db.query(User).filter(User.email == email_b).first()
        assert db_user_b is not None
        tenant_b_id = db_user_b.tenant_id
        
        # Get verification token B from DB
        auth_token_b = db.query(AuthToken).filter(
            AuthToken.user_id == db_user_b.id,
            AuthToken.token_type == 'email_verification'
        ).first()
        assert auth_token_b is not None
        
        # Verify Email B
        verify_response_b = client.get(f"/api/v1/verify-email?token={auth_token_b.token}")
        assert verify_response_b.status_code == 200, verify_response_b.text
        
        # Login B
        login_b = client.post("/api/v1/login", data={
            "username": email_b,
            "password": password
        })
        token_b = login_b.json()["access_token"]
        
        # Tenant B tries to query Tenant A's client/job using Tenant B token & Tenant A header
        cross_headers = {
            "Authorization": f"Bearer {token_b}",
            "X-Tenant-ID": str(tenant_id) # Tenant A ID
        }
        
        cross_response = client.get(f"/api/v1/jobs/{job_id}", headers=cross_headers)
        assert cross_response.status_code == 403, f"Expected 403, got {cross_response.status_code}"
        assert "User does not have access to this tenant context" in cross_response.json()["detail"]
        
    finally:
        # Global DB Teardown / Cleanup
        db.close()
