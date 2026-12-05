from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.notifications.models import Notification
from apps.notifications.services import notify
from apps.tickets.models import Ticket


class Command(BaseCommand):
    help = "Remind ticket holders of events starting within 24 hours (run hourly with cron)."

    def handle(self, *args, **options):
        now = timezone.now()
        rows = Ticket.objects.filter(
            status="valid", event__status="published",
            event__start_datetime__gt=now, event__start_datetime__lte=now + timedelta(hours=24),
        ).select_related("event", "attendee")
        sent = 0
        for user, event in {(t.attendee, t.event) for t in rows}:
            title = f"یادآوری: {event.title}"[:150]
            if not Notification.objects.filter(user=user, title=title, notification_type="reminder").exists():
                notify(user, title, "رویداد شما کمتر از ۲۴ ساعت دیگر شروع می‌شود.", "reminder", email=True)
                sent += 1
        self.stdout.write(f"{sent} reminders sent")
