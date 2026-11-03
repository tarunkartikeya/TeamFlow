from django.db import models
from django.conf import settings
from apps.common.models import TenantModel

class AuditLog(TenantModel):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='audit_actions')
    action = models.CharField(max_length=255, db_index=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    status_code = models.PositiveSmallIntegerField(default=200)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = 'teamflow_audit_logs'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['organization', 'action']),
            models.Index(fields=['organization', 'created_at']),
        ]
