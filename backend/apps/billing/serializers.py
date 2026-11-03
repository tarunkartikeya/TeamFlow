from rest_framework import serializers
from .models import Invoice, InvoiceItem, Payment

class InvoiceItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = InvoiceItem
        fields = ('id', 'description', 'quantity', 'unit_price', 'total_amount')

class InvoiceSerializer(serializers.ModelSerializer):
    items = InvoiceItemSerializer(many=True, read_only=True)
    organization_name = serializers.CharField(source='organization.name', read_only=True)

    class Meta:
        model = Invoice
        fields = (
            'id', 'organization', 'organization_name', 'subscription', 'invoice_number',
            'amount_due', 'amount_paid', 'currency', 'status', 'billing_period_start',
            'billing_period_end', 'stripe_invoice_id', 'items', 'created_at'
        )
        read_only_fields = fields

class PaymentSerializer(serializers.ModelSerializer):
    invoice_number = serializers.CharField(source='invoice.invoice_number', read_only=True)

    class Meta:
        model = Payment
        fields = (
            'id', 'organization', 'invoice', 'invoice_number', 'amount', 'currency',
            'status', 'stripe_payment_intent_id', 'payment_method', 'error_message', 'created_at'
        )
        read_only_fields = fields
