from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from .models import SubscriptionPlan, Subscription
from .serializers import SubscriptionPlanSerializer, SubscriptionSerializer
from apps.common.permissions import IsSuperAdmin, IsTenantOwner, IsTenantMember
from middleware.tenant_context import get_current_tenant_id
from apps.organizations.models import Organization
from django.shortcuts import get_object_or_404
from django.utils import timezone

class SubscriptionPlanListView(generics.ListCreateAPIView):
    queryset = SubscriptionPlan.objects.filter(is_active=True).order_by('price_monthly')
    serializer_class = SubscriptionPlanSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsSuperAdmin()]
        return [permissions.AllowAny()]

class SubscriptionPlanDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = SubscriptionPlan.objects.all()
    serializer_class = SubscriptionPlanSerializer
    permission_classes = [IsSuperAdmin]

class CurrentSubscriptionView(generics.RetrieveAPIView):
    serializer_class = SubscriptionSerializer
    permission_classes = [IsTenantMember]

    def get_object(self):
        tenant_id = get_current_tenant_id()
        sub = Subscription.objects.filter(organization_id=tenant_id).select_related('plan').first()
        if not sub:
            org = get_object_or_404(Organization, id=tenant_id)
            plan = SubscriptionPlan.objects.filter(tier=SubscriptionPlan.FREE).first()
            now = timezone.now()
            sub = Subscription.objects.create(
                organization=org,
                plan=plan,
                status=Subscription.ACTIVE,
                current_period_start=now,
                current_period_end=now + timezone.timedelta(days=365)
            )
        return sub

@api_view(['POST'])
@permission_classes([IsTenantOwner])
def cancel_subscription(request):
    tenant_id = get_current_tenant_id()
    sub = Subscription.objects.filter(organization_id=tenant_id, status=Subscription.ACTIVE).first()
    if not sub:
        return Response({"error": "No active subscription found to cancel."}, status=status.HTTP_404_NOT_FOUND)

    sub.cancel_at_period_end = True
    sub.save(update_fields=['cancel_at_period_end', 'updated_at'])
    return Response({
        "message": f"Subscription will cancel at end of billing cycle ({sub.current_period_end.strftime('%Y-%m-%d')}).",
        "subscription": SubscriptionSerializer(sub).data
    })
