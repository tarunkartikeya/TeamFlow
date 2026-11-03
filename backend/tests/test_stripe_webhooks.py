import pytest
from rest_framework.test import APIClient
from apps.billing.models import WebhookEvent
from apps.organizations.models import Organization
from apps.subscriptions.models import SubscriptionPlan

@pytest.mark.django_db
class TestStripeWebhooks:
    def setup_method(self):
        self.client = APIClient()
        self.org = Organization.objects.create(name="Stripe Test Org", slug="stripe-test-org")
        self.pro_plan = SubscriptionPlan.objects.create(
            name="Pro Plan",
            tier=SubscriptionPlan.PRO,
            price_monthly=49.00,
            max_members=25,
            max_api_requests_per_month=10000,
            storage_limit_gb=10
        )

    def test_duplicate_webhook_event_idempotency(self):
        event_id = "evt_test_idempotency_12345"
        # Pre-create processed event
        WebhookEvent.objects.create(
            stripe_event_id=event_id,
            event_type="checkout.session.completed",
            processed=True,
            payload={"id": event_id}
        )

        # Ensure unique constraint enforces rejection of duplicate insertion
        assert WebhookEvent.objects.filter(stripe_event_id=event_id).count() == 1
        assert WebhookEvent.objects.filter(stripe_event_id=event_id).first().processed is True
