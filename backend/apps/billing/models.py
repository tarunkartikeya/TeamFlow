from django.db import models
from apps.common.models import TimeStampedModel, TenantModel

class Invoice(TenantModel):
    DRAFT = 'DRAFT'
    OPEN = 'OPEN'
    PAID = 'PAID'
    OVERDUE = 'OVERDUE'
    UNCOLLECTIBLE = 'UNCOLLECTIBLE'
    VOID = 'VOID'

    STATUS_CHOICES = (
        (DRAFT, 'Draft'),
        (OPEN, 'Open'),
        (PAID, 'Paid'),
        (OVERDUE, 'Overdue'),
        (UNCOLLECTIBLE, 'Uncollectible'),
        (VOID, 'Void'),
    )

    subscription = models.ForeignKey('subscriptions.Subscription', on_delete=models.SET_NULL, null=True, related_name='invoices')
    invoice_number = models.CharField(max_length=50, unique=True, db_index=True)
    amount_due = models.DecimalField(max_digits=10, decimal_places=2)
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    currency = models.CharField(max_length=10, default='usd')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=OPEN, db_index=True)
    billing_period_start = models.DateTimeField()
    billing_period_end = models.DateTimeField()
    stripe_invoice_id = models.CharField(max_length=100, blank=True)
    pdf_url = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = 'teamflow_invoices'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['organization', 'status']),
            models.Index(fields=['organization', 'invoice_number']),
        ]

    def __str__(self):
        return f"{self.invoice_number} - {self.organization.name} (${self.amount_due} - {self.status})"

class InvoiceItem(TenantModel):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='items')
    description = models.CharField(max_length=255)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        db_table = 'teamflow_invoice_items'

class Payment(TenantModel):
    SUCCEEDED = 'SUCCEEDED'
    FAILED = 'FAILED'
    PENDING = 'PENDING'

    STATUS_CHOICES = (
        (SUCCEEDED, 'Succeeded'),
        (FAILED, 'Failed'),
        (PENDING, 'Pending'),
    )

    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='payments')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=10, default='usd')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=PENDING)
    stripe_payment_intent_id = models.CharField(max_length=100, blank=True)
    payment_method = models.CharField(max_length=50, default='credit_card')
    error_message = models.TextField(blank=True)

    class Meta:
        db_table = 'teamflow_payments'
        ordering = ['-created_at']

class WebhookEvent(TimeStampedModel):
    stripe_event_id = models.CharField(max_length=150, unique=True, db_index=True)
    event_type = models.CharField(max_length=100, db_index=True)
    processed = models.BooleanField(default=False)
    payload = models.JSONField(default=dict)
    error = models.TextField(blank=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'teamflow_webhook_events'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.event_type} ({self.stripe_event_id})"
