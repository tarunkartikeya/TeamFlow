import csv
from django.http import HttpResponse
from rest_framework import generics, status, permissions
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from .models import Invoice, Payment
from .serializers import InvoiceSerializer, PaymentSerializer
from .services.invoice_pdf import generate_invoice_pdf_buffer
from .services.stripe_service import StripeService
from apps.subscriptions.models import SubscriptionPlan, Subscription
from apps.organizations.models import Organization
from apps.common.permissions import IsTenantMember, IsTenantOwner, IsSuperAdmin
from middleware.tenant_context import get_current_tenant_id
from django.shortcuts import get_object_or_404
from django.utils import timezone

class InvoiceListView(generics.ListAPIView):
    serializer_class = InvoiceSerializer
    permission_classes = [IsTenantMember]

    def get_queryset(self):
        user = self.request.user
        if getattr(user, 'is_superadmin', False) and self.request.query_params.get('all') == 'true':
            return Invoice.all_objects.all().order_by('-created_at')
        tenant_id = get_current_tenant_id()
        return Invoice.objects.filter(organization_id=tenant_id).order_by('-created_at')

class InvoiceDetailView(generics.RetrieveAPIView):
    serializer_class = InvoiceSerializer
    permission_classes = [IsTenantMember]

    def get_queryset(self):
        return Invoice.objects.all()

@api_view(['GET'])
@permission_classes([IsTenantMember])
def download_invoice_pdf(request, pk):
    invoice = get_object_or_404(Invoice, id=pk)
    pdf_buffer = generate_invoice_pdf_buffer(invoice)
    response = HttpResponse(pdf_buffer.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="Invoice-{invoice.invoice_number}.pdf"'
    return response

@api_view(['GET'])
@permission_classes([IsTenantMember])
def export_invoices_csv(request):
    tenant_id = get_current_tenant_id()
    invoices = Invoice.objects.filter(organization_id=tenant_id).order_by('-created_at')

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="invoices_history.csv"'

    writer = csv.writer(response)
    writer.writerow(['Invoice Number', 'Date', 'Amount Due', 'Amount Paid', 'Currency', 'Status', 'Billing Start', 'Billing End'])

    for inv in invoices:
        writer.writerow([
            inv.invoice_number,
            inv.created_at.strftime('%Y-%m-%d'),
            inv.amount_due,
            inv.amount_paid,
            inv.currency.upper(),
            inv.status,
            inv.billing_period_start.strftime('%Y-%m-%d'),
            inv.billing_period_end.strftime('%Y-%m-%d'),
        ])

    return response

class PaymentListView(generics.ListAPIView):
    serializer_class = PaymentSerializer
    permission_classes = [IsTenantMember]

    def get_queryset(self):
        user = self.request.user
        if getattr(user, 'is_superadmin', False) and self.request.query_params.get('all') == 'true':
            return Payment.all_objects.all().order_by('-created_at')
        tenant_id = get_current_tenant_id()
        return Payment.objects.filter(organization_id=tenant_id).order_by('-created_at')

@api_view(['POST'])
@permission_classes([IsTenantOwner])
def create_checkout_session(request):
    tenant_id = get_current_tenant_id()
    org = get_object_or_404(Organization, id=tenant_id)
    plan_id = request.data.get('plan_id')
    plan = get_object_or_404(SubscriptionPlan, id=plan_id)

    success_url = request.data.get('success_url', 'http://localhost:3000/organization/billing/success')
    cancel_url = request.data.get('cancel_url', 'http://localhost:3000/organization/billing')

    try:
        session_data = StripeService.create_checkout_session(org, plan, success_url, cancel_url)
        return Response(session_data)
    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
@permission_classes([IsTenantOwner])
def dev_mock_upgrade(request):
    """
    Local development endpoint allowing testing of plan upgrades without live credit cards.
    Creates an OPEN invoice first, then settles it with a logged development test payment.
    """
    tenant_id = get_current_tenant_id()
    org = get_object_or_404(Organization, id=tenant_id)
    plan_id = request.data.get('plan_id')
    plan = get_object_or_404(SubscriptionPlan, id=plan_id)

    # 1. Update organization resource quotas
    org.max_members = plan.max_members
    org.max_api_requests_per_month = plan.max_api_requests_per_month
    org.storage_limit_gb = plan.storage_limit_gb
    org.save()

    # 2. Update active subscription
    now = timezone.now()
    sub, _ = Subscription.objects.update_or_create(
        organization=org,
        defaults={
            'plan': plan,
            'status': Subscription.ACTIVE,
            'current_period_start': now,
            'current_period_end': now + timezone.timedelta(days=30),
            'cancel_at_period_end': False,
        }
    )

    # 3. Create invoice with lifecycle: OPEN -> PAID
    inv_num = f"INV-{now.strftime('%Y%m')}-{str(org.id)[:6].upper()}"
    invoice, _ = Invoice.objects.get_or_create(
        organization=org,
        invoice_number=inv_num,
        defaults={
            'subscription': sub,
            'amount_due': plan.price_monthly,
            'amount_paid': 0.00,
            'status': Invoice.OPEN,
            'billing_period_start': now,
            'billing_period_end': now + timezone.timedelta(days=30),
        }
    )

    # 4. Settle invoice with development test payment
    Payment.objects.create(
        organization=org,
        invoice=invoice,
        amount=plan.price_monthly,
        status=Payment.SUCCEEDED,
        payment_method='[DEV MOCK] Simulated Payment Method',
        stripe_payment_intent_id='pi_mock_dev_test'
    )
    invoice.status = Invoice.PAID
    invoice.amount_paid = plan.price_monthly
    invoice.save(update_fields=['status', 'amount_paid', 'updated_at'])

    return Response({
        "message": f"Successfully activated {plan.name} in development mode.",
        "plan": plan.name,
        "invoice_number": invoice.invoice_number,
        "limits": {
            "members": org.max_members,
            "api_requests": org.max_api_requests_per_month,
            "storage_gb": org.storage_limit_gb
        }
    })
