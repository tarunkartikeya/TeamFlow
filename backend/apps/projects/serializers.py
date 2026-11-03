from rest_framework import serializers
from .models import Project
from apps.accounts.serializers import UserSerializer

class ProjectSerializer(serializers.ModelSerializer):
    owner_details = UserSerializer(source='owner', read_only=True)
    task_count = serializers.SerializerMethodField()
    completed_task_count = serializers.SerializerMethodField()
    progress_percentage = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = (
            'id', 'organization', 'name', 'description', 'status', 'priority',
            'owner', 'owner_details', 'start_date', 'target_end_date',
            'task_count', 'completed_task_count', 'progress_percentage',
            'created_at', 'updated_at'
        )
        read_only_fields = ('id', 'organization', 'created_at', 'updated_at')

    def get_task_count(self, obj):
        return obj.tasks.count()

    def get_completed_task_count(self, obj):
        return obj.tasks.filter(status='DONE').count()

    def get_progress_percentage(self, obj):
        total = obj.tasks.count()
        if total == 0:
            return 0
        done = obj.tasks.filter(status='DONE').count()
        return int((done / total) * 100)
