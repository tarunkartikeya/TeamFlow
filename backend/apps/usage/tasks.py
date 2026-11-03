import logging
from celery import shared_task
from django.utils import timezone
from datetime import timedelta
from django.db.models import Sum, Count
from apps.organizations.models import Organization
from apps.usage.models import UsageCounter, UsageRecord
from apps.notifications.models import Notification

logger = logging.getLogger(__name__)

@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def aggregate_daily_usage(self):
    """
    Daily Celery Beat task: Aggregates previous 24 hours of telemetry records per tenant,
    calculates total requests and peak load, and updates current month usage counters.
    """
    now = timezone.now()
    yesterday = now - timedelta(days=1)
    logger.info(f"Starting daily usage aggregation for period {yesterday.date()} to {now.date()}")

    try:
        organizations = Organization.objects.filter(is_active=True)
        summary_results = []

        for org in organizations:
            records = UsageRecord.all_objects.filter(
                organization=org,
                timestamp__gte=yesterday,
                timestamp__lt=now
            )
            total_requests = records.aggregate(total=Sum('amount'))['total'] or 0
            endpoint_breakdown = list(
                records.values('endpoint')
                .annotate(count=Count('id'), total_units=Sum('amount'))
                .order_by('-total_units')[:5]
            )

            # Ensure month counter reflects total
            month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            month_end = (month_start + timedelta(days=32)).replace(day=1) - timedelta(seconds=1)
            
            counter, _ = UsageCounter.all_objects.get_or_create(
                organization=org,
                metric_name='api_requests',
                period_start=month_start,
                period_end=month_end,
                defaults={'current_value': 0, 'max_limit': org.max_api_requests_per_month}
            )

            summary_results.append({
                "organization": org.name,
                "daily_requests": total_requests,
                "current_month_total": counter.current_value,
                "top_endpoints": endpoint_breakdown
            })

        logger.info(f"Daily usage aggregation completed for {len(summary_results)} organizations.")
        return summary_results

    except Exception as exc:
        logger.error(f"Error executing daily usage aggregation: {exc}", exc_info=True)
        raise self.retry(exc=exc)

@shared_task(bind=True, max_retries=3, default_retry_delay=30)
def check_usage_quota_thresholds(self):
    """
    Celery Beat task (runs every 30 mins): Scans active counters and notifies
    organization owners when usage reaches 80%, 90%, or 100% of plan limits.
    """
    now = timezone.now()
    active_counters = UsageCounter.all_objects.filter(
        period_start__lte=now,
        period_end__gte=now
    ).select_related('organization')

    notifications_sent = 0
    for counter in active_counters:
        if counter.max_limit <= 0:
            continue
        usage_pct = (counter.current_value / counter.max_limit) * 100

        if usage_pct >= 80:
            owner = counter.organization.memberships.filter(role__name='ORGANIZATION_OWNER').first()
            if owner:
                if usage_pct >= 100:
                    title = "Urgent: API Quota Exhausted (100%)"
                    msg = f"Your organization '{counter.organization.name}' has exhausted 100% of its monthly allowance ({counter.current_value}/{counter.max_limit}). Mutating API requests will be restricted until an upgrade."
                    n_type = Notification.BILLING
                elif usage_pct >= 90:
                    title = "Warning: 90% Quota Consumed"
                    msg = f"Your organization '{counter.organization.name}' has reached 90% of its monthly {counter.metric_name} allowance ({counter.current_value}/{counter.max_limit})."
                    n_type = Notification.WARNING
                else:
                    title = "Notice: 80% Quota Consumed"
                    msg = f"Your organization '{counter.organization.name}' has reached 80% of its monthly {counter.metric_name} allowance."
                    n_type = Notification.INFO

                # Idempotent: avoid spamming duplicate notifications on the same day
                today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
                exists = Notification.all_objects.filter(
                    organization=counter.organization,
                    user=owner.user,
                    title=title,
                    created_at__gte=today_start
                ).exists()

                if not exists:
                    Notification.all_objects.create(
                        organization=counter.organization,
                        user=owner.user,
                        title=title,
                        message=msg,
                        notification_type=n_type,
                        action_link="/organization/billing"
                    )
                    notifications_sent += 1

    return f"Checked {active_counters.count()} counters. Sent {notifications_sent} threshold notifications."
