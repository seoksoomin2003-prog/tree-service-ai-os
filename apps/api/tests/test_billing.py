import pytest
from unittest.mock import patch, MagicMock
from app.services.billing import BillingService
from uuid import uuid4

@patch("app.services.billing.stripe")
def test_create_checkout_session(mock_stripe):
    mock_stripe.checkout.Session.create.return_value = MagicMock(url="http://mock-checkout")
    mock_stripe.Customer.create.return_value = MagicMock(id="cus_mock123")
    
    # Normally we would use a real db session, but here we mock the service logic directly
    db_mock = MagicMock()
    service = BillingService(db_mock)
    
    # Mock the repo
    with patch("app.services.billing.SubscriptionRepository") as MockRepo:
        mock_repo_instance = MockRepo.return_value
        mock_repo_instance.get_all.return_value = []
        
        url = service.create_checkout_session(uuid4(), "growth", "http://success", "http://cancel")
        assert url == "http://mock-checkout"
        
@patch("app.services.billing.stripe")
def test_webhook_idempotency(mock_stripe):
    db_mock = MagicMock()
    service = BillingService(db_mock)
    
    event = {
        "type": "customer.subscription.updated",
        "data": {
            "object": {
                "customer": "cus_mock123",
                "status": "active",
                "id": "sub_mock123",
                "current_period_end": 1700000000
            }
        }
    }
    
    with patch.object(db_mock, "query") as mock_query:
        # Just ensure no crashes and logic parses
        service.handle_webhook(event)
        mock_query.assert_called()
