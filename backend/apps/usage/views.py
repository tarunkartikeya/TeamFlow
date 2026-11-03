from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from .models import UsageCounter, UsageRecord
from .serializers import UsageCounterSerializer, UsageRecordSerializer
from apps.common.permissions import IsTenantMember, IsSuperAdmin
from middleware.tenant_context import get_current_tenant_id
from django.utils import timezone
from django.db.models import Sum, Count
from django.db.models.functions import TruncDate
from datetime import timedelta

class UsageCounterListView(generics.ListAPIView):
    serializer_class = UsageCounterSerializer
    permission_classes = [IsTenantMember]

    def get_queryset(self):
        tenant_id = get_current_tenant_id()
        now = timezone.now()
        return UsageCounter.objects.filter(
            organization_id=tenant_id,
            period_start__lte=now,
            period_end__gte=now
        )

class UsageRecordListView(generics.ListAPIView):
    serializer_class = UsageRecordSerializer
    permission_classes = [IsTenantMember]

    def get_queryset(self):
        tenant_id = get_current_tenant_id()
        return UsageRecord.objects.filter(organization_id=tenant_id).order_by('-timestamp')[:100]

@api_view(['GET'])
@permission_classes([IsTenantMember])
def usage_analytics(request):
    """
    Provides historical 30-day API usage trends for Recharts graph visualization.
    """
    tenant_id = get_current_tenant_id()
    thirty_days_ago = timezone.now() - timedelta(days=30)

    daily_usage = (
        UsageRecord.objects.filter(organization_id=tenant_id, timestamp__gte=thirty_days_ago)
        .annotate(date=TruncDate('timestamp'))
        .values('date')
        .annotate(total_requests=Sum('amount'))
        .order_by('date')
    )

    data = [
        {
            "date": item['date'].strftime('%Y-%m-%d'),
            "requests": item['total_requests']
        }
        for item in daily_usage
    ]

    # Counter summary
    now = timezone.now()
    counter = UsageCounter.objects.filter(
        organization_id=tenant_id,
        metric_name='api_requests',
        period_start__lte=now,
        period_end__gte=now
    ).first()

    return Response({
        "trends": data,
        "current_quota": {
            "used": counter.current_value if counter else 0,
            "max": counter.max_limit if counter else 1000,
            "percentage": round((counter.current_value / counter.max_limit) * 100, 2) if counter and counter.max_limit else 0
        }
    })
