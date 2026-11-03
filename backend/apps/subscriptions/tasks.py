import logging
from celery import shared_task
from django.utils import timezone
from .models import Subscription
from apps.notifications.models import Notification

logger = logging.getLogger(__name__)

@shared_task
def check_subscription_expiries():
    """
    Daily Celery Beat task: Checks for subscriptions expiring within 3 days or already expired.
    """
    now = timezone.now()
    warning_threshold = now + timezone.timedelta(days=3)

    # 1. Subscriptions expiring soon
    expiring_soon = Subscription.all_objects.filter(
        status=Subscription.ACTIVE,
        current_period_end__lte=warning_threshold,
        current_period_end__gt=now,
        cancel_at_period_end=True
    ).select_related('organization')

    for sub in expiring_soon:
        owner_membership = sub.organization.memberships.filter(role__name='ORGANIZATION_OWNER').first()
        if owner_membership:
            Notification.objects.get_or_create(
                organization=sub.organization,
                user=owner_membership.user,
                title="Subscription Ending Soon",
                notification_type=Notification.BILLING,
                defaults={
                    "message": f"Your {sub.plan.name} will end on {sub.current_period_end.strftime('%Y-%m-%d')}.",
                    "action_link": "/organization/billing"
                }
            )

    # 2. Subscriptions past end date that were scheduled for cancellation
    expired = Subscription.all_objects.filter(
        status=Subscription.ACTIVE,
        current_period_end__lte=now,
        cancel_at_period_end=True
    )
    for sub in expired:
        sub.status = Subscription.CANCELED
        sub.save(update_fields=['status', 'updated_at'])
        logger.info(f"Marked subscription {sub.id} for organization {sub.organization.name} as CANCELED")

    return f"Checked {expiring_soon.count()} expiring and updated {expired.count()} expired subscriptions."
