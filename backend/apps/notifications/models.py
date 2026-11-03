from django.db import models
from django.conf import settings
from apps.common.models import TenantModel

class Notification(TenantModel):
    INFO = 'INFO'
    WARNING = 'WARNING'
    BILLING = 'BILLING'
    SUCCESS = 'SUCCESS'

    TYPE_CHOICES = (
        (INFO, 'Information'),
        (WARNING, 'Warning'),
        (BILLING, 'Billing Alert'),
        (SUCCESS, 'Success'),
    )

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=200)
    message = models.TextField()
    notification_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default=INFO)
    is_read = models.BooleanField(default=False)
    action_link = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = 'teamflow_notifications'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['organization', 'user', 'is_read']),
        ]
