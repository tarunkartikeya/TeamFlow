from rest_framework import serializers
from .models import AuditLog
from apps.accounts.serializers import UserSerializer

class AuditLogSerializer(serializers.ModelSerializer):
    actor_email = serializers.EmailField(source='actor.email', read_only=True)

    class Meta:
        model = AuditLog
        fields = ('id', 'organization', 'actor', 'actor_email', 'action', 'ip_address', 'status_code', 'metadata', 'created_at')
        read_only_fields = fields
