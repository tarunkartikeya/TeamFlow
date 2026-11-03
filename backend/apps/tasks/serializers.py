from rest_framework import serializers
from .models import Task, TaskComment
from apps.projects.models import Project
from apps.accounts.serializers import UserSerializer
from middleware.tenant_context import get_current_tenant_id

class TaskCommentSerializer(serializers.ModelSerializer):
    author_details = UserSerializer(source='author', read_only=True)

    class Meta:
        model = TaskComment
        fields = ('id', 'task', 'author', 'author_details', 'content', 'created_at')
        read_only_fields = ('id', 'created_at')

    def validate(self, attrs):
        task = attrs.get('task')
        active_tenant = get_current_tenant_id()
        if task and active_tenant and str(task.organization_id) != str(active_tenant):
            raise serializers.ValidationError("Cannot comment on a task belonging to a different organization.")
        return attrs

class TaskSerializer(serializers.ModelSerializer):
    assignee_details = UserSerializer(source='assignee', read_only=True)
    creator_details = UserSerializer(source='creator', read_only=True)
    project_name = serializers.CharField(source='project.name', read_only=True)
    comments = TaskCommentSerializer(many=True, read_only=True)

    class Meta:
        model = Task
        fields = (
            'id', 'organization', 'project', 'project_name', 'title', 'description',
            'status', 'priority', 'assignee', 'assignee_details', 'creator', 'creator_details',
            'due_date', 'estimated_hours', 'comments', 'created_at', 'updated_at'
        )
        read_only_fields = ('id', 'organization', 'created_at', 'updated_at')

    def validate(self, attrs):
        project = attrs.get('project')
        active_tenant = get_current_tenant_id()
        # Strictly reject cross-tenant project references
        if project and active_tenant and str(project.organization_id) != str(active_tenant):
            raise serializers.ValidationError({
                "project": "Cross-tenant violation: Selected project belongs to a different organization."
            })
        return attrs
