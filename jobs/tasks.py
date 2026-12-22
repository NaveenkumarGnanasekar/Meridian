from jobs.celery_app import app

@app.task(name="jobs.tasks.run_nightly_scoring")
def run_nightly_scoring():
    """Build features as of today, run every model's score.run(), write predictions."""

@app.task(name="jobs.tasks.send_lead_reminders")
def send_lead_reminders():
    """Find leads with no contact or an upcoming appointment and send a reminder (respect consent)."""
