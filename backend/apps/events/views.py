import hashlib
from datetime import timedelta

from django.db.models import Min, Q
from django.utils import timezone
from django.utils.crypto import get_random_string
from django.utils.dateparse import parse_date
from django.utils.text import slugify
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.integrations.weather import forecast_for
from apps.notifications.services import notify
from apps.organizations.access import org_ids_for, require

from . import services, states
from .models import CATEGORIES, Event, EventView
from .serializers import EventDetailSerializer, EventListSerializer, EventWriteSerializer


class EventViewSet(viewsets.ModelViewSet):
    http_method_names = ["get", "post", "patch", "delete"]
    public_actions = {"list", "retrieve", "featured", "popular", "categories", "record_view", "weather"}

    def get_permissions(self):
        if self.action in self.public_actions:
            return [AllowAny()]
        return super().get_permissions()

    def get_serializer_class(self):
        if self.action in {"create", "partial_update"}:
            return EventWriteSerializer
        if self.action in {"list", "featured", "popular"}:
            return EventListSerializer
        return EventDetailSerializer

    def get_queryset(self):
        qs = Event.objects.select_related("organization").prefetch_related("ticket_types")
        user = self.request.user
        mine = Q(organization_id__in=org_ids_for(user))
        if self.action == "list":
            if self.request.query_params.get("mine") == "1":
                return self._filter(qs.filter(mine))
            return self._filter(qs.filter(status__in=states.PUBLIC, end_datetime__gte=timezone.now()))
        if user.is_authenticated and user.is_superuser:
            return qs
        return qs.filter(Q(status__in=states.PUBLIC) | mine)

    def _filter(self, qs):
        p = self.request.query_params
        if p.get("q"):
            qs = qs.filter(title__icontains=p["q"])
        if p.get("city"):
            qs = qs.filter(Q(city__icontains=p["city"]) | Q(venue_name__icontains=p["city"]))
        for field in ("category", "event_type"):
            if p.get(field):
                qs = qs.filter(**{field: p[field]})
        if p.get("organization", "").isdigit():
            qs = qs.filter(organization_id=p["organization"])
        for param, lookup in (("date_from", "start_datetime__date__gte"), ("date_to", "start_datetime__date__lte")):
            if p.get(param):
                try:
                    day = parse_date(p[param])
                except ValueError:
                    day = None
                if not day:
                    raise ValidationError({param: "تاریخ نامعتبر است."})
                qs = qs.filter(**{lookup: day})
        qs = qs.annotate(lowest=Min("ticket_types__price", filter=Q(ticket_types__is_active=True)))
        if p.get("price") == "free":
            qs = qs.filter(lowest=0)
        elif p.get("price") == "paid":
            qs = qs.filter(lowest__gt=0)
        ordering = {"newest": "-created_at", "popular": "-popularity_score", "price": "lowest",
                    "-price": "-lowest", "soon": "start_datetime"}
        return qs.order_by(ordering.get(p.get("ordering"), "start_datetime"), "pk")

    def perform_create(self, serializer):
        org = serializer.validated_data["organization"]
        require(self.request.user, org.pk, "events")
        base = slugify(serializer.validated_data["title"], allow_unicode=True) or "event"
        serializer.save(slug=f"{base[:200]}-{get_random_string(6).lower()}")

    def perform_update(self, serializer):
        event = serializer.instance
        require(self.request.user, event.organization_id, "events")
        if event.current_status in (states.COMPLETED, states.CANCELLED, states.ARCHIVED):
            raise ValidationError({"detail": "این رویداد دیگر قابل ویرایش نیست."})
        before = (event.start_datetime, event.venue_name, event.address)
        event = serializer.save()
        if event.status == states.PUBLISHED and before != (event.start_datetime, event.venue_name, event.address):
            holders = {t.attendee for t in event.tickets.filter(status="valid").select_related("attendee")}
            for user in holders:
                notify(user, "تغییر زمان یا مکان", f"اطلاعات «{event.title}» تغییر کرد.", "change", email=True)

    def perform_destroy(self, instance):
        require(self.request.user, instance.organization_id, "events")
        if instance.status != states.DRAFT or instance.orders.exists():
            raise ValidationError({"detail": "فقط پیش‌نویس بدون سفارش حذف می‌شود."})
        instance.ticket_types.all().delete()
        instance.delete()

    def _managed(self):
        event = self.get_object()
        require(self.request.user, event.organization_id, "events")
        return event

    @action(detail=True, methods=["post"])
    def publish(self, request, pk=None):
        event = self._managed()
        services.publish(event, request.user)
        return Response({"status": event.status})

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        return Response({"status": services.cancel(self._managed(), request.user).status})

    @action(detail=True, methods=["post"])
    def archive(self, request, pk=None):
        event = self._managed()
        services.set_status(event, states.ARCHIVED, request.user)
        return Response({"status": event.status})

    def _cards(self, qs):
        return Response(self.get_serializer(qs[:6], many=True).data)

    def _upcoming(self):
        return self.get_queryset().filter(status__in=states.PUBLIC, end_datetime__gte=timezone.now())

    @action(detail=False)
    def featured(self, request):
        return self._cards(self._upcoming().filter(is_featured=True).order_by("start_datetime"))

    @action(detail=False)
    def popular(self, request):
        return self._cards(self._upcoming().order_by("-popularity_score", "start_datetime"))

    @action(detail=False)
    def categories(self, request):
        return Response([{"value": v, "label": label} for v, label in CATEGORIES])

    @action(detail=True, methods=["post"], url_path="view")
    def record_view(self, request, pk=None):
        event = self.get_object()
        if request.user.is_authenticated:
            raw = f"user:{request.user.pk}"
        else:
            raw = f"{request.META.get('REMOTE_ADDR')}:{request.META.get('HTTP_USER_AGENT', '')}"
        EventView.objects.get_or_create(
            event=event, visitor_key=hashlib.sha256(raw.encode()).hexdigest(), day=timezone.localdate(),
            defaults={"user": request.user if request.user.is_authenticated else None})
        return Response(status=204)

    @action(detail=True)
    def weather(self, request, pk=None):
        event = self.get_object()
        near = timezone.now() <= event.start_datetime <= timezone.now() + timedelta(days=15)
        if event.event_type != "in_person" or event.latitude is None or event.longitude is None or not near:
            return Response({"available": False})
        return Response(forecast_for(event.latitude, event.longitude, timezone.localdate(event.start_datetime)))
