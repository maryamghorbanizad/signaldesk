from django.conf import settings
from django.db import models


class CheckIn(models.Model):
    """One successful entry per ticket, enforced by the database."""
    ticket = models.OneToOneField("tickets.Ticket", on_delete=models.PROTECT, related_name="checkin")
    event = models.ForeignKey("events.Event", on_delete=models.PROTECT, related_name="checkins")
    checked_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    checked_at = models.DateTimeField(auto_now_add=True)
    gate = models.CharField(max_length=60, blank=True)
    manual = models.BooleanField(default=False)

    class Meta:
        ordering = ["-checked_at"]
