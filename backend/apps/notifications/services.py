from django.db import transaction

from apps.integrations.email import send_email

from .models import Notification


def notify(user, title, message, kind="info", email=False):
    Notification.objects.create(user=user, title=title, message=message, notification_type=kind)
    if email:
        # Only after commit: never announce a purchase that was rolled back.
        transaction.on_commit(lambda: send_email(user.email, title, message))
