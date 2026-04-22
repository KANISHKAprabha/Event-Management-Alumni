import os
from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "alumin_event.settings")

app = Celery("alumin_event")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()  # It'll find tasks.py inside installed apps

# Add payment verification schedule
try:
    from events.celery_beat_schedule import PAYMENT_VERIFICATION_SCHEDULE
    app.conf.beat_schedule.update(PAYMENT_VERIFICATION_SCHEDULE)
    print("✅ Payment verification schedule loaded successfully")
except ImportError as e:
    print(f"⚠️ Could not load payment verification schedule: {e}")