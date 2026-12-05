from django.db import models


class EventPopularitySnapshot(models.Model):
    event = models.ForeignKey("events.Event", on_delete=models.CASCADE, related_name="popularity_history")
    score = models.FloatField()
    calculated_at = models.DateTimeField(auto_now_add=True)
