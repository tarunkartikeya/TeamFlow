from rest_framework import serializers
from .models import UsageCounter, UsageRecord

class UsageCounterSerializer(serializers.ModelSerializer):
    percentage_used = serializers.SerializerMethodField()
    remaining_quota = serializers.SerializerMethodField()

    class Meta:
        model = UsageCounter
        fields = (
            'id', 'organization', 'metric_name', 'period_start', 'period_end',
            'current_value', 'max_limit', 'percentage_used', 'remaining_quota', 'updated_at'
        )
        read_only_fields = fields

    def get_percentage_used(self, obj):
        if obj.max_limit == 0:
            return 100
        return min(100, round((obj.current_value / obj.max_limit) * 100, 2))

    def get_remaining_quota(self, obj):
        return max(0, obj.max_limit - obj.current_value)

class UsageRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = UsageRecord
        fields = ('id', 'metric_name', 'amount', 'endpoint', 'status_code', 'timestamp')
        read_only_fields = fields
