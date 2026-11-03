from rest_framework import serializers
from .models import Organization

class OrganizationSerializer(serializers.ModelSerializer):
    active_subscription_plan = serializers.SerializerMethodField()
    member_count = serializers.SerializerMethodField()

    class Meta:
        model = Organization
        fields = (
            'id', 'name', 'slug', 'logo_url', 'website', 'is_active',
            'max_members', 'max_api_requests_per_month', 'storage_limit_gb',
            'active_subscription_plan', 'member_count', 'created_at', 'updated_at'
        )
        read_only_fields = ('id', 'slug', 'created_at', 'updated_at')

    def get_active_subscription_plan(self, obj):
        sub = obj.subscriptions.filter(status='ACTIVE').select_related('plan').first()
        return sub.plan.name if sub and sub.plan else "Free Plan"

    def get_member_count(self, obj):
        return obj.memberships.filter(is_active=True).count()
