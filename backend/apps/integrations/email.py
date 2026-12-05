"""Resend email API. Without a key the mail is printed to the console."""
import json
import logging
import urllib.request

from django.conf import settings

logger = logging.getLogger(__name__)


def send_email(to, subject, text):
    from apps.notifications.models import EmailLog

    status = "sent"
    if not settings.RESEND_API_KEY:
        print(f"\n--- EMAIL to {to}\n{subject}\n{text}\n---")
        status = "console"
    else:
        request = urllib.request.Request(
            "https://api.resend.com/emails",
            data=json.dumps({"from": settings.EMAIL_FROM, "to": [to], "subject": subject, "text": text}).encode(),
            headers={"Authorization": f"Bearer {settings.RESEND_API_KEY}",
                     "Content-Type": "application/json", "User-Agent": "SignalDesk/1.0"},
        )
        try:
            urllib.request.urlopen(request, timeout=8).close()
        except OSError:
            logger.exception("email failed")
            status = "failed"
    EmailLog.objects.create(recipient=to, subject=subject[:200], status=status)
