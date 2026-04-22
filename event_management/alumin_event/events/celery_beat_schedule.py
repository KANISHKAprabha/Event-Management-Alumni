"""
Celery Beat schedule configuration for payment verification
Add this to your main celery.py file
"""

from celery.schedules import crontab

# Payment verification schedule
PAYMENT_VERIFICATION_SCHEDULE = {
    'verify-pending-payments-every-15min': {
        'task': 'events.tasks.verify_pending_payments',
        'schedule': crontab(minute='*/15'),  # Run every 15 minutes
        'args': (1,)  # Check payments from last 1 day (recent payments)
    },
    'verify-pending-payments-every-hour': {
        'task': 'events.tasks.verify_pending_payments',
        'schedule': crontab(minute=0),  # Run every hour at minute 0
        'args': (7,)  # Check payments from last 7 days
    },
    'verify-pending-payments-daily': {
        'task': 'events.tasks.verify_pending_payments',
        'schedule': crontab(hour=2, minute=0),  # Run daily at 2 AM
        'args': (30,)  # Check payments from last 30 days
    },
}

# Add to your main celery.py file:
"""
from celery import Celery
from events.celery_beat_schedule import PAYMENT_VERIFICATION_SCHEDULE

app = Celery('alumin_event')
app.config_from_object('django.conf:settings', namespace='CELERY')

# Add payment verification schedule
app.conf.beat_schedule.update(PAYMENT_VERIFICATION_SCHEDULE)
"""
