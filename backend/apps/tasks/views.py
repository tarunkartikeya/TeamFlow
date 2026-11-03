from rest_framework import viewsets, permissions, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from .models import Task, TaskComment
from .serializers import TaskSerializer, TaskCommentSerializer
from apps.common.permissions import IsTenantMember
from middleware.tenant_context import get_current_tenant_id
from apps.usage.services.metering import track_api_usage

class TaskViewSet(viewsets.ModelViewSet):
    serializer_class = TaskSerializer
    permission_classes = [IsTenantMember]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['project', 'status', 'priority', 'assignee']
    search_fields = ['title', 'description']
    ordering_fields = ['created_at', 'due_date', 'priority', 'status']

    def get_queryset(self):
        return Task.objects.all().select_related('project', 'assignee', 'creator').prefetch_related('comments__author')

    def perform_create(self, serializer):
        track_api_usage(self.request, metric='api_requests', amount=1)
        serializer.save(
            organization_id=get_current_tenant_id(),
            creator=self.request.user
        )

    @action(detail=True, methods=['post'])
    def change_status(self, request, pk=None):
        task = self.get_object()
        new_status = request.data.get('status')
        if new_status not in [Task.TODO, Task.IN_PROGRESS, Task.IN_REVIEW, Task.DONE]:
            return Response({"error": "Invalid status value."}, status=status.HTTP_400_BAD_REQUEST)
        task.status = new_status
        task.save(update_fields=['status', 'updated_at'])
        return Response(TaskSerializer(task).data)

    @action(detail=True, methods=['post'])
    def add_comment(self, request, pk=None):
        task = self.get_object()
        content = request.data.get('content')
        if not content:
            return Response({"error": "Content cannot be empty."}, status=status.HTTP_400_BAD_REQUEST)
        
        comment = TaskComment.objects.create(
            organization_id=get_current_tenant_id(),
            task=task,
            author=request.user,
            content=content
        )
        return Response(TaskCommentSerializer(comment).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['get'])
    def kanban_board(self, request):
        project_id = request.query_params.get('project')
        qs = self.get_queryset()
        if project_id:
            qs = qs.filter(project_id=project_id)

        tasks = TaskSerializer(qs, many=True).data
        columns = {
            "TODO": [t for t in tasks if t['status'] == 'TODO'],
            "IN_PROGRESS": [t for t in tasks if t['status'] == 'IN_PROGRESS'],
            "IN_REVIEW": [t for t in tasks if t['status'] == 'IN_REVIEW'],
            "DONE": [t for t in tasks if t['status'] == 'DONE'],
        }
        return Response(columns)
