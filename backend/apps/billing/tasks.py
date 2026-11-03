import os
import io
import csv
import logging
from celery import shared_task
from django.utils import timezone
from datetime import timedelta
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from apps.organizations.models import Organization
from apps.billing.models import Invoice, InvoiceItem, Payment
from apps.subscriptions.models import Subscription
from apps.notifications.models import Notification
from .services.invoice_pdf import generate_invoice_pdf_buffer

logger = logging.getLogger(__name__)

@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def generate_monthly_invoices(self):
    """
    Monthly Celery Beat task (runs on the 1st of each month):
    Calculates billing for active subscriptions across all organizations.
    Creates invoices in OPEN status (never automatically PAID without verified payment).
    """
    now = timezone.now()
    period_start = (now - timedelta(days=28)).replace(day=1, hour=0, minute=0, second=0)
    period_end = now

    active_subs = Subscription.all_objects.filter(status=Subscription.ACTIVE).select_related('organization', 'plan')
    invoices_created = 0

    for sub in active_subs:
        if sub.plan.price_monthly <= 0:
            continue

        inv_num = f"INV-{now.strftime('%Y%m')}-{str(sub.organization.id)[:6].upper()}"
        if not Invoice.all_objects.filter(invoice_number=inv_num).exists():
            # Invoice is created as OPEN, requiring payment confirmation
            invoice = Invoice.all_objects.create(
                organization=sub.organization,
                subscription=sub,
                invoice_number=inv_num,
                amount_due=sub.plan.price_monthly,
                amount_paid=0.00,
                status=Invoice.OPEN,
                billing_period_start=period_start,
                billing_period_end=period_end
            )
            InvoiceItem.all_objects.create(
                organization=sub.organization,
                invoice=invoice,
                description=f"TEAMFLOW {sub.plan.name} Monthly Subscription Fee",
                quantity=1,
                unit_price=sub.plan.price_monthly,
                total_amount=sub.plan.price_monthly
            )

            # Trigger asynchronous PDF invoice generation
            generate_invoice_pdf_task.delay(str(invoice.id))
            invoices_created += 1

    logger.info(f"Generated {invoices_created} monthly invoices in OPEN status.")
    return f"Generated {invoices_created} monthly invoices."

@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_payment_reminder_notifications(self):
    """
    Daily Celery Beat task: Scans OPEN invoices:
    - If > 3 days old: Dispatches payment reminder notification.
    - If > 14 days old: Transitions status to OVERDUE and alerts owner.
    """
    now = timezone.now()
    three_days_ago = now - timedelta(days=3)
    fourteen_days_ago = now - timedelta(days=14)

    # 1. Overdue invoices
    overdue_invoices = Invoice.all_objects.filter(
        status=Invoice.OPEN,
        created_at__lte=fourteen_days_ago
    ).select_related('organization')

    for inv in overdue_invoices:
        inv.status = Invoice.OVERDUE
        inv.save(update_fields=['status', 'updated_at'])
        owner = inv.organization.memberships.filter(role__name='ORGANIZATION_OWNER').first()
        if owner:
            Notification.all_objects.create(
                organization=inv.organization,
                user=owner.user,
                title=f"Invoice #{inv.invoice_number} is Overdue",
                message=f"Invoice #{inv.invoice_number} for ${inv.amount_due} is past due. Please settle payment to prevent service interruption.",
                notification_type=Notification.BILLING,
                action_link="/organization/billing"
            )

    # 2. Open invoices reminder (3 to 13 days old)
    reminder_invoices = Invoice.all_objects.filter(
        status=Invoice.OPEN,
        created_at__lte=three_days_ago,
        created_at__gt=fourteen_days_ago
    ).select_related('organization')

    reminders_sent = 0
    for inv in reminder_invoices:
        owner = inv.organization.memberships.filter(role__name='ORGANIZATION_OWNER').first()
        if owner:
            today_start = now.replace(hour=0, minute=0, second=0)
            already_reminded = Notification.all_objects.filter(
                organization=inv.organization,
                user=owner.user,
                title__contains=inv.invoice_number,
                created_at__gte=today_start
            ).exists()

            if not already_reminded:
                Notification.all_objects.create(
                    organization=inv.organization,
                    user=owner.user,
                    title=f"Payment Reminder: Invoice #{inv.invoice_number}",
                    message=f"This is a reminder that invoice #{inv.invoice_number} (${inv.amount_due}) is awaiting payment.",
                    notification_type=Notification.INFO,
                    action_link="/organization/billing"
                )
                reminders_sent += 1

    return f"Updated {overdue_invoices.count()} overdue invoices. Dispatched {reminders_sent} reminders."

@shared_task(bind=True, max_retries=3)
def generate_invoice_pdf_task(self, invoice_id):
    """
    Asynchronous PDF invoice generation using ReportLab.
    Saves PDF file to media storage and stores the URL in invoice.pdf_url.
    """
    try:
        invoice = Invoice.all_objects.get(id=invoice_id)
        buffer = generate_invoice_pdf_buffer(invoice)
        filename = f"invoices/{invoice.organization.id}/Invoice_{invoice.invoice_number}.pdf"
        file_path = default_storage.save(filename, ContentFile(buffer.getvalue()))
        invoice.pdf_url = file_path
        invoice.save(update_fields=['pdf_url', 'updated_at'])
        logger.info(f"Successfully generated and stored PDF invoice {invoice.invoice_number} at {file_path}")
        return file_path
    except Exception as exc:
        logger.error(f"Failed to generate PDF for invoice {invoice_id}: {exc}")
        raise self.retry(exc=exc)

@shared_task
def generate_csv_usage_report(organization_id, start_date_str, end_date_str):
    """
    Asynchronous CSV usage report generation.
    """
    from apps.usage.models import UsageRecord
    records = UsageRecord.all_objects.filter(
        organization_id=organization_id,
        timestamp__gte=start_date_str,
        timestamp__lte=end_date_str
    ).order_by('-timestamp')

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Timestamp', 'Metric', 'Amount', 'Endpoint', 'Status Code'])
    for r in records:
        writer.writerow([r.timestamp.isoformat(), r.metric_name, r.amount, r.endpoint, r.status_code])

    filename = f"reports/{organization_id}/usage_{start_date_str}_{end_date_str}.csv"
    saved_path = default_storage.save(filename, ContentFile(output.getvalue().encode('utf-8')))
    logger.info(f"Generated CSV usage report at {saved_path}")
    return saved_path
