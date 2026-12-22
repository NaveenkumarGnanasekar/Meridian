from celery import Celery
from celery.schedules import crontab

app = Celery("meridian", broker="redis://localhost:6379/0")
app.conf.beat_schedule = {
    "nightly-scoring": {"task": "jobs.tasks.run_nightly_scoring", "schedule": crontab(hour=2, minute=0)},
    "lead-reminders": {"task": "jobs.tasks.send_lead_reminders", "schedule": crontab(minute="*/15")},
}
