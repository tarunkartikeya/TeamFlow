from django.db import models
from django.db.models import F, Q
from apps.common.models import TenantModel

class UsageCounter(TenantModel):
    METRIC_CHOICES = (
        ('api_requests', 'API Requests'),
        ('storage_bytes', 'Storage Bytes'),
    )

    metric_name = models.CharField(max_length=50, choices=METRIC_CHOICES, db_index=True)
    period_start = models.DateTimeField(db_index=True)
    period_end = models.DateTimeField(db_index=True)
    current_value = models.BigIntegerField(default=0)
    max_limit = models.BigIntegerField(default=1000)

    class Meta:
        db_table = 'teamflow_usage_counters'
        unique_together = ('organization', 'metric_name', 'period_start', 'period_end')
        indexes = [
            models.Index(fields=['organization', 'metric_name']),
            models.Index(fields=['period_start', 'period_end']),
        ]
        constraints = [
            models.CheckConstraint(
                check=Q(current_value__lte=F('max_limit')),
                name='check_quota_not_exceeded'
            )
        ]

    def __str__(self):
        return f"{self.organization.name} - {self.metric_name}: {self.current_value}/{self.max_limit}"

class UsageRecord(TenantModel):
    metric_name = models.CharField(max_length=50, db_index=True)
    amount = models.IntegerField(default=1)
    endpoint = models.CharField(max_length=255, blank=True)
    status_code = models.PositiveSmallIntegerField(default=200)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = 'teamflow_usage_records'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['organization', 'timestamp']),
            models.Index(fields=['organization', 'metric_name']),
        ]
