from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.events import states
from apps.events.models import Event
from apps.events.serializers import EventListSerializer

from .models import FavoriteEvent


class FavoritesView(APIView):
    def get(self, request):
        rows = (FavoriteEvent.objects.filter(user=request.user, event__status__in=states.PUBLIC)
                .select_related("event__organization").prefetch_related("event__ticket_types"))
        return Response([
            {"id": f.pk, "event": EventListSerializer(f.event, context={"request": request}).data}
            for f in rows])

    def post(self, request):
        event_id = str(request.data.get("event", ""))
        if not event_id.isdigit():
            return Response({"detail": "رویداد نامعتبر است."}, status=400)
        event = get_object_or_404(Event, pk=event_id, status__in=states.PUBLIC)
        favorite, _ = FavoriteEvent.objects.get_or_create(user=request.user, event=event)
        return Response({"id": favorite.pk}, status=201)


class FavoriteDeleteView(APIView):
    def delete(self, request, pk):
        get_object_or_404(FavoriteEvent, pk=pk, user=request.user).delete()
        return Response(status=204)
