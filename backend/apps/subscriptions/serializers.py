from rest_framework import serializers
from .models import SubscriptionPlan, Subscription

class SubscriptionPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubscriptionPlan
        fields = (
            'id', 'name', 'tier', 'description', 'price_monthly', 'price_yearly',
            'max_members', 'max_api_requests_per_month', 'storage_limit_gb',
            'features', 'is_active', 'created_at'
        )
        read_only_fields = ('id', 'created_at')

class SubscriptionSerializer(serializers.ModelSerializer):
    plan_details = SubscriptionPlanSerializer(source='plan', read_only=True)
    organization_name = serializers.CharField(source='organization.name', read_only=True)

    class Meta:
        model = Subscription
        fields = (
            'id', 'organization', 'organization_name', 'plan', 'plan_details',
            'status', 'stripe_subscription_id', 'current_period_start', 'current_period_end',
            'cancel_at_period_end', 'created_at', 'updated_at'
        )
        read_only_fields = ('id', 'organization', 'created_at', 'updated_at')
