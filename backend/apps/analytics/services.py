from datetime import timedelta

from django.db.models import Count
from django.utils import timezone

from apps.events.models import Event

from .models import EventPopularitySnapshot
from .scoring import popularity


def refresh_popularity():
    now = timezone.now()
    week = now - timedelta(days=7)
    events = list(Event.objects.filter(status="published", end_datetime__gte=now))
    sold = {e.pk: e.tickets.filter(issued_at__gte=week).exclude(status="cancelled").count() for e in events}
    views = {e.pk: e.views.filter(viewed_at__gte=week).count() for e in events}
    registered = dict(Event.objects.filter(pk__in=sold, tickets__status__in=["valid", "used"])
                      .annotate(n=Count("tickets")).values_list("pk", "n"))
    for event in events:
        event.popularity_score = popularity(
            sold[event.pk], max(sold.values()), views[event.pk], max(views.values()),
            registered.get(event.pk, 0), event.capacity, (now - event.created_at).days)
    Event.objects.bulk_update(events, ["popularity_score"])
    EventPopularitySnapshot.objects.bulk_create(
        [EventPopularitySnapshot(event=e, score=e.popularity_score) for e in events])
    return len(events)
