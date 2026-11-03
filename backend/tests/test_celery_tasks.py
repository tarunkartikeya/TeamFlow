import pytest
from django.utils import timezone
from datetime import timedelta
from apps.organizations.models import Organization
from apps.subscriptions.models import SubscriptionPlan, Subscription
from apps.usage.models import UsageCounter, UsageRecord
from apps.billing.models import Invoice
from apps.notifications.models import Notification
from apps.memberships.models import Role, Membership
from django.contrib.auth import get_user_model
from apps.usage.tasks import aggregate_daily_usage, check_usage_quota_thresholds
from apps.billing.tasks import generate_monthly_invoices, send_payment_reminder_notifications

User = get_user_model()

@pytest.mark.django_db
class TestCeleryTasks:
    def setup_method(self):
        self.owner_role, _ = Role.objects.get_or_create(name=Role.ORGANIZATION_OWNER)
        self.org = Organization.objects.create(name="Celery Test Org", slug="celery-test-org")
        self.owner = User.objects.create_user(email="owner@celerytest.com", password="Password123!")
        Membership.objects.create(organization=self.org, user=self.owner, role=self.owner_role)

        self.plan = SubscriptionPlan.objects.create(
            name="Pro Plan",
            tier=SubscriptionPlan.PRO,
            price_monthly=49.00,
            max_members=25,
            max_api_requests_per_month=10000,
            storage_limit_gb=10
        )
        self.sub = Subscription.objects.create(
            organization=self.org,
            plan=self.plan,
            status=Subscription.ACTIVE,
            current_period_start=timezone.now() - timedelta(days=30),
            current_period_end=timezone.now()
        )

    def test_daily_usage_aggregation_task(self):
        # Seed records in past 24 hours
        UsageRecord.all_objects.create(
            organization=self.org,
            metric_name='api_requests',
            amount=5,
            endpoint='/api/tasks/'
        )
        result = aggregate_daily_usage()
        assert len(result) >= 1
        org_result = next(r for r in result if r['organization'] == self.org.name)
        assert org_result['daily_requests'] >= 5

    def test_generate_monthly_invoices_creates_open_invoices(self):
        """Verify invoice is generated in OPEN status, never automatically PAID."""
        result = generate_monthly_invoices()
        invoices = Invoice.all_objects.filter(organization=self.org)
        assert invoices.exists()
        latest_inv = invoices.first()
        assert latest_inv.status == Invoice.OPEN
        assert latest_inv.amount_due == 49.00
        assert latest_inv.amount_paid == 0.00

    def test_quota_threshold_alert_notification(self):
        now = timezone.now()
        period_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        period_end = (period_start + timedelta(days=32)).replace(day=1) - timedelta(seconds=1)

        # Counter at 95%
        UsageCounter.all_objects.create(
            organization=self.org,
            metric_name='api_requests',
            period_start=period_start,
            period_end=period_end,
            current_value=950,
            max_limit=1000
        )
        check_usage_quota_thresholds()
        notifications = Notification.all_objects.filter(organization=self.org, user=self.owner)
        assert notifications.exists()
        assert "90%" in notifications.first().title or "Quota" in notifications.first().title

    def test_payment_reminder_and_overdue_transition(self):
        # Invoice 15 days old in OPEN status
        old_invoice = Invoice.all_objects.create(
            organization=self.org,
            invoice_number="INV-OLD-TEST-001",
            amount_due=49.00,
            amount_paid=0.00,
            status=Invoice.OPEN,
            billing_period_start=timezone.now() - timedelta(days=45),
            billing_period_end=timezone.now() - timedelta(days=15),
            created_at=timezone.now() - timedelta(days=15)
        )
        # Update created_at directly because auto_now_add ignores create kwarg
        Invoice.all_objects.filter(id=old_invoice.id).update(created_at=timezone.now() - timedelta(days=15))

        send_payment_reminder_notifications()
        old_invoice.refresh_from_db()
        assert old_invoice.status == Invoice.OVERDUE
