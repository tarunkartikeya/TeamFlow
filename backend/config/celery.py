import os
from celery import Celery
from celery.schedules import crontab

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

app = Celery('teamflow')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()

app.conf.beat_schedule = {
    'daily-usage-aggregation': {
        'task': 'apps.usage.tasks.aggregate_daily_usage',
        'schedule': crontab(hour=0, minute=5),
    },
    'monthly-billing-calculation': {
        'task': 'apps.billing.tasks.generate_monthly_invoices',
        'schedule': crontab(day_of_month=1, hour=1, minute=0),
    },
    'subscription-expiry-checks': {
        'task': 'apps.subscriptions.tasks.check_subscription_expiries',
        'schedule': crontab(hour=2, minute=0),
    },
    'usage-quota-warning-alerts': {
        'task': 'apps.usage.tasks.check_usage_quota_thresholds',
        'schedule': crontab(minute='*/30'),
    },
    'invoice-payment-reminders': {
        'task': 'apps.billing.tasks.send_payment_reminder_notifications',
        'schedule': crontab(hour=8, minute=0),
    },
}

@app.task(bind=True)
def debug_task(self):
    print(f'Request: {self.request!r}')
