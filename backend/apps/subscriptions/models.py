from django.db import models
from apps.common.models import TimeStampedModel, TenantModel

class SubscriptionPlan(TimeStampedModel):
    FREE = 'FREE'
    PRO = 'PRO'
    ENTERPRISE = 'ENTERPRISE'

    TIER_CHOICES = (
        (FREE, 'Free Plan'),
        (PRO, 'Pro Plan'),
        (ENTERPRISE, 'Enterprise Plan'),
    )

    name = models.CharField(max_length=100)
    tier = models.CharField(max_length=20, choices=TIER_CHOICES, unique=True)
    description = models.TextField(blank=True)
    price_monthly = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    price_yearly = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)

    # Configurable limits
    max_members = models.PositiveIntegerField(default=5)
    max_api_requests_per_month = models.PositiveIntegerField(default=1000)
    storage_limit_gb = models.PositiveIntegerField(default=1)

    features = models.JSONField(default=dict, blank=True)
    stripe_price_id = models.CharField(max_length=100, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'teamflow_subscription_plans'
        ordering = ['price_monthly']

    def __str__(self):
        return f"{self.name} (${self.price_monthly}/mo)"

class Subscription(TenantModel):
    TRIALING = 'TRIALING'
    ACTIVE = 'ACTIVE'
    PAST_DUE = 'PAST_DUE'
    CANCELED = 'CANCELED'
    UNPAID = 'UNPAID'

    STATUS_CHOICES = (
        (TRIALING, 'Trialing'),
        (ACTIVE, 'Active'),
        (PAST_DUE, 'Past Due'),
        (CANCELED, 'Canceled'),
        (UNPAID, 'Unpaid'),
    )

    organization = models.ForeignKey(
        'organizations.Organization',
        on_delete=models.CASCADE,
        related_name='subscriptions',
        db_index=True
    )
    plan = models.ForeignKey(SubscriptionPlan, on_delete=models.PROTECT, related_name='subscriptions')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=ACTIVE, db_index=True)
    stripe_subscription_id = models.CharField(max_length=100, blank=True, db_index=True)
    stripe_customer_id = models.CharField(max_length=100, blank=True)
    current_period_start = models.DateTimeField()
    current_period_end = models.DateTimeField(db_index=True)
    cancel_at_period_end = models.BooleanField(default=False)

    class Meta:
        db_table = 'teamflow_subscriptions'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['organization', 'status']),
        ]

    def __str__(self):
        return f"{self.organization.name} - {self.plan.name} ({self.status})"
