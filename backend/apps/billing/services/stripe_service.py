import stripe
import logging
from django.conf import settings
from apps.billing.models import WebhookEvent, Invoice, Payment
from apps.subscriptions.models import Subscription, SubscriptionPlan
from apps.organizations.models import Organization
from django.utils import timezone
from django.db import transaction

logger = logging.getLogger(__name__)

stripe.api_key = settings.STRIPE_SECRET_KEY

class StripeService:
    @staticmethod
    def is_configured():
        return bool(
            settings.STRIPE_ENABLED and
            settings.STRIPE_SECRET_KEY and
            not settings.STRIPE_SECRET_KEY.startswith('sk_test_sample')
        )

    @staticmethod
    def create_checkout_session(organization, plan, success_url, cancel_url):
        if not StripeService.is_configured():
            logger.info("Stripe credentials unconfigured - providing simulated development session")
            return {
                "id": "cs_test_mock_dev_session",
                "url": f"{success_url}?session_id=cs_test_mock_dev_session&plan_id={plan.id}",
                "mode": "development_mock"
            }

        try:
            session = stripe.checkout.Session.create(
                payment_method_types=['card'],
                line_items=[{
                    'price_data': {
                        'currency': 'usd',
                        'product_data': {
                            'name': f"TEAMFLOW {plan.name}",
                            'description': plan.description or f"TEAMFLOW {plan.tier} Tier Subscription",
                        },
                        'unit_amount': int(plan.price_monthly * 100),
                        'recurring': {'interval': 'month'},
                    },
                    'quantity': 1,
                }],
                mode='subscription',
                success_url=success_url + "?session_id={CHECKOUT_SESSION_ID}",
                cancel_url=cancel_url,
                client_reference_id=str(organization.id),
                metadata={
                    'organization_id': str(organization.id),
                    'plan_id': str(plan.id),
                }
            )
            return {"id": session.id, "url": session.url, "mode": "stripe"}
        except Exception as e:
            logger.error(f"Failed to create Stripe checkout session: {e}")
            raise

    @staticmethod
    def process_webhook_event(payload, sig_header):
        """
        Validates webhook HMAC signature, guarantees idempotency via unique stripe_event_id,
        and atomically transitions invoices and subscriptions based on verified payment.
        """
        if not StripeService.is_configured():
            return {"status": "ignored_in_dev_mock"}

        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
            )
        except ValueError as e:
            logger.error("Invalid webhook payload")
            raise e
        except stripe.error.SignatureVerificationError as e:
            logger.error("Invalid webhook signature")
            raise e

        event_id = event['id']
        event_type = event['type']

        with transaction.atomic():
            # Idempotency check: Reject duplicate webhook processing
            if WebhookEvent.objects.filter(stripe_event_id=event_id).exists():
                logger.info(f"Stripe webhook event {event_id} already processed. Skipping.")
                return {"status": "already_processed"}

            webhook_record = WebhookEvent.objects.create(
                stripe_event_id=event_id,
                event_type=event_type,
                payload=event
            )

            try:
                if event_type == 'checkout.session.completed':
                    session = event['data']['object']
                    org_id = session.get('client_reference_id') or session.get('metadata', {}).get('organization_id')
                    plan_id = session.get('metadata', {}).get('plan_id')
                    if org_id and plan_id:
                        org = Organization.objects.get(id=org_id)
                        plan = SubscriptionPlan.objects.get(id=plan_id)

                        # Upgrade organization limits
                        org.max_members = plan.max_members
                        org.max_api_requests_per_month = plan.max_api_requests_per_month
                        org.storage_limit_gb = plan.storage_limit_gb
                        org.save()

                        # Update or create subscription
                        now = timezone.now()
                        sub, _ = Subscription.objects.update_or_create(
                            organization=org,
                            defaults={
                                'plan': plan,
                                'status': Subscription.ACTIVE,
                                'stripe_subscription_id': session.get('subscription', ''),
                                'stripe_customer_id': session.get('customer', ''),
                                'current_period_start': now,
                                'current_period_end': now + timezone.timedelta(days=30),
                                'cancel_at_period_end': False,
                            }
                        )

                        # Create paid invoice
                        inv_num = f"INV-{now.strftime('%Y%m')}-{str(org.id)[:6].upper()}"
                        invoice, _ = Invoice.objects.update_or_create(
                            organization=org,
                            invoice_number=inv_num,
                            defaults={
                                'subscription': sub,
                                'amount_due': plan.price_monthly,
                                'amount_paid': plan.price_monthly,
                                'status': Invoice.PAID,
                                'billing_period_start': now,
                                'billing_period_end': now + timezone.timedelta(days=30),
                                'stripe_invoice_id': session.get('invoice', '')
                            }
                        )

                        # Record successful payment
                        Payment.objects.create(
                            organization=org,
                            invoice=invoice,
                            amount=plan.price_monthly,
                            status=Payment.SUCCEEDED,
                            stripe_payment_intent_id=session.get('payment_intent', ''),
                            payment_method='stripe_checkout'
                        )
                        logger.info(f"Successfully activated subscription and settled invoice for {org.name}")

                elif event_type == 'invoice.payment_succeeded':
                    stripe_inv = event['data']['object']
                    stripe_inv_id = stripe_inv.get('id')
                    invoice = Invoice.all_objects.filter(stripe_invoice_id=stripe_inv_id).first()
                    if invoice:
                        invoice.status = Invoice.PAID
                        invoice.amount_paid = invoice.amount_due
                        invoice.save(update_fields=['status', 'amount_paid', 'updated_at'])
                        Payment.objects.create(
                            organization=invoice.organization,
                            invoice=invoice,
                            amount=invoice.amount_due,
                            status=Payment.SUCCEEDED,
                            stripe_payment_intent_id=stripe_inv.get('payment_intent', ''),
                            payment_method='stripe_invoice'
                        )

                elif event_type == 'invoice.payment_failed':
                    stripe_inv = event['data']['object']
                    stripe_inv_id = stripe_inv.get('id')
                    invoice = Invoice.all_objects.filter(stripe_invoice_id=stripe_inv_id).first()
                    if invoice:
                        invoice.status = Invoice.OVERDUE
                        invoice.save(update_fields=['status', 'updated_at'])
                        if invoice.subscription:
                            invoice.subscription.status = Subscription.PAST_DUE
                            invoice.subscription.save(update_fields=['status', 'updated_at'])

                elif event_type == 'customer.subscription.deleted':
                    stripe_sub = event['data']['object']
                    sub_id = stripe_sub.get('id')
                    sub = Subscription.all_objects.filter(stripe_subscription_id=sub_id).first()
                    if sub:
                        sub.status = Subscription.CANCELED
                        sub.save(update_fields=['status', 'updated_at'])

                webhook_record.processed = True
                webhook_record.processed_at = timezone.now()
                webhook_record.save(update_fields=['processed', 'processed_at'])
                return {"status": "success"}

            except Exception as ex:
                webhook_record.error = str(ex)
                webhook_record.save(update_fields=['error'])
                logger.error(f"Error handling webhook {event_id}: {ex}")
                raise ex
