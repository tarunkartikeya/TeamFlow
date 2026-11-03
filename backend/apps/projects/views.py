from rest_framework import viewsets, permissions, filters
from django_filters.rest_framework import DjangoFilterBackend
from .models import Project
from .serializers import ProjectSerializer
from apps.common.permissions import IsTenantMember, IsTenantAdmin
from middleware.tenant_context import get_current_tenant_id
from apps.usage.services.metering import track_api_usage

class ProjectViewSet(viewsets.ModelViewSet):
    serializer_class = ProjectSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'priority', 'owner']
    search_fields = ['name', 'description']
    ordering_fields = ['created_at', 'name', 'priority', 'target_end_date']

    def get_permissions(self):
        if self.action in ['create', 'destroy']:
            return [IsTenantAdmin()]
        return [IsTenantMember()]

    def get_queryset(self):
        # TenantManager automatically scopes to current_tenant_id
        return Project.objects.all().select_related('owner')

    def perform_create(self, serializer):
        # Charge API usage for creating resources
        track_api_usage(self.request, metric='api_requests', amount=1)
        serializer.save(
            organization_id=get_current_tenant_id(),
            owner=self.request.user if not serializer.validated_data.get('owner') else serializer.validated_data['owner']
        )
