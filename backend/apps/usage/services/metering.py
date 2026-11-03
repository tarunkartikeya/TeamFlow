import logging
from django.db import transaction
from django.utils import timezone
from datetime import timedelta
from apps.usage.models import UsageCounter, UsageRecord
from apps.common.exceptions import QuotaExceededException
from middleware.tenant_context import get_current_tenant_id

logger = logging.getLogger(__name__)

def consume_quota_atomic(organization_id, metric_name='api_requests', amount=1, endpoint=''):
    """
    Thread-safe, concurrency-safe atomic quota consumption.
    Uses PostgreSQL row-level locking (select_for_update) inside an atomic transaction
    combined with database-level check constraints to strictly prevent quota overruns
    under simultaneous request bursts.
    """
    now = timezone.now()
    period_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    period_end = (period_start + timedelta(days=32)).replace(day=1) - timedelta(seconds=1)

    with transaction.atomic():
        counter, created = UsageCounter.objects.select_for_update().get_or_create(
            organization_id=organization_id,
            metric_name=metric_name,
            period_start=period_start,
            period_end=period_end,
            defaults={'current_value': 0, 'max_limit': 1000}
        )

        if counter.current_value + amount > counter.max_limit:
            logger.warning(
                f"Organization {organization_id} exceeded quota for {metric_name}: "
                f"{counter.current_value}/{counter.max_limit}"
            )
            raise QuotaExceededException(
                f"Organization quota exceeded for '{metric_name}'. "
                f"Used: {counter.current_value}/{counter.max_limit}. Upgrade your subscription to continue."
            )

        counter.current_value += amount
        counter.save(update_fields=['current_value', 'updated_at'])

        # Record telemetry event
        UsageRecord.objects.create(
            organization_id=organization_id,
            metric_name=metric_name,
            amount=amount,
            endpoint=endpoint,
            status_code=200
        )
        return counter.current_value

def track_api_usage(request, metric='api_requests', amount=1):
    """Helper to consume quota for an incoming request"""
    tenant_id = getattr(request, 'tenant_id', None) or get_current_tenant_id()
    if not tenant_id:
        return
    consume_quota_atomic(
        organization_id=tenant_id,
        metric_name=metric,
        amount=amount,
        endpoint=request.path
    )
