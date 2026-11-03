import pytest
import concurrent.futures
from django.utils import timezone
from datetime import timedelta
from apps.organizations.models import Organization
from apps.usage.models import UsageCounter
from apps.usage.services.metering import consume_quota_atomic
from apps.common.exceptions import QuotaExceededException

@pytest.mark.django_db(transaction=True)
class TestConcurrencyBilling:
    def setup_method(self):
        self.org = Organization.objects.create(name="Metered Org", slug="metered-org")
        now = timezone.now()
        self.period_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        self.period_end = (self.period_start + timedelta(days=32)).replace(day=1) - timedelta(seconds=1)

    def test_atomic_quota_consumption_sequential(self):
        counter = UsageCounter.objects.create(
            organization=self.org,
            metric_name='api_requests',
            period_start=self.period_start,
            period_end=self.period_end,
            current_value=999,
            max_limit=1000
        )

        # 1 request remaining: 1st request succeeds
        consume_quota_atomic(organization_id=self.org.id, metric_name='api_requests', amount=1)
        counter.refresh_from_db()
        assert counter.current_value == 1000

        # Next request must be rejected with QuotaExceededException
        with pytest.raises(QuotaExceededException):
            consume_quota_atomic(organization_id=self.org.id, metric_name='api_requests', amount=1)

        counter.refresh_from_db()
        # Ensure quota did not exceed limit
        assert counter.current_value == 1000

    def test_ten_simultaneous_requests_competing_for_one_slot(self):
        """
        Scenario: An organization has 1 API call remaining (999/1000).
        Ten requests arrive simultaneously. Exactly 1 must succeed and 9 must be rejected.
        """
        counter = UsageCounter.objects.create(
            organization=self.org,
            metric_name='api_requests',
            period_start=self.period_start,
            period_end=self.period_end,
            current_value=999,
            max_limit=1000
        )

        successes = 0
        failures = 0

        def attempt_consumption():
            try:
                consume_quota_atomic(organization_id=self.org.id, metric_name='api_requests', amount=1)
                return True
            except QuotaExceededException:
                return False

        # Execute 10 competing worker threads
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(attempt_consumption) for _ in range(10)]
            for future in concurrent.futures.as_completed(futures):
                if future.result():
                    successes += 1
                else:
                    failures += 1

        counter.refresh_from_db()
        assert successes == 1, f"Expected exactly 1 success, got {successes}"
        assert failures == 9, f"Expected exactly 9 rejections, got {failures}"
        assert counter.current_value == 1000, f"Expected counter to cap at 1000, got {counter.current_value}"
