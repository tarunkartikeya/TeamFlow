from rest_framework import generics
from .models import AuditLog
from .serializers import AuditLogSerializer
from apps.common.permissions import IsTenantAdmin, IsSuperAdmin
from middleware.tenant_context import get_current_tenant_id

class AuditLogListView(generics.ListAPIView):
    serializer_class = AuditLogSerializer
    permission_classes = [IsTenantAdmin]

    def get_queryset(self):
        user = self.request.user
        if getattr(user, 'is_superadmin', False) and self.request.query_params.get('all') == 'true':
            return AuditLog.all_objects.all().select_related('actor').order_by('-created_at')
        tenant_id = get_current_tenant_id()
        return AuditLog.objects.filter(organization_id=tenant_id).select_related('actor').order_by('-created_at')
