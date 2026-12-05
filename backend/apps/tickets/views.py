from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, viewsets
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.events import states
from apps.events.models import Event
from apps.organizations.access import can, org_ids_for, require

from .models import DiscountCode, Ticket, TicketType
from .serializers import DiscountSerializer, TicketDetailSerializer, TicketSerializer, TicketTypeSerializer


class EventTicketTypesView(APIView):
    def get_permissions(self):
        return [AllowAny()] if self.request.method == "GET" else super().get_permissions()

    def get(self, request, event_id):
        event = get_object_or_404(Event, pk=event_id)
        manager = can(request.user, event.organization_id, "tickets")
        if event.status not in states.PUBLIC and not (
                manager or can(request.user, event.organization_id, "events")):
            raise NotFound()
        rows = event.ticket_types.all() if manager else event.ticket_types.filter(is_active=True)
        return Response(TicketTypeSerializer(rows, many=True).data)

    def post(self, request, event_id):
        event = get_object_or_404(Event, pk=event_id)
        require(request.user, event.organization_id, "tickets")
        data = TicketTypeSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        data.save(event=event)
        return Response(data.data, status=201)


class TicketTypeView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = TicketTypeSerializer
    http_method_names = ["patch", "delete"]

    def get_queryset(self):
        return TicketType.objects.filter(event__organization_id__in=org_ids_for(self.request.user, "tickets"))

    def perform_destroy(self, instance):
        if instance.order_items.exists():
            instance.is_active = False
            instance.save(update_fields=["is_active"])
        else:
            instance.delete()


class DiscountViewSet(viewsets.ModelViewSet):
    serializer_class = DiscountSerializer
    http_method_names = ["get", "post", "patch", "delete"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return DiscountCode.objects.none()
        return DiscountCode.objects.filter(organization_id__in=org_ids_for(self.request.user, "tickets"))

    def perform_create(self, serializer):
        require(self.request.user, serializer.validated_data["organization"].pk, "tickets")
        serializer.save()


class DiscountValidateView(APIView):
    throttle_scope = "discount"

    def post(self, request):
        from apps.orders.services import find_discount

        event_id = str(request.data.get("event", ""))
        if not event_id.isdigit():
            raise ValidationError({"event": "رویداد نامعتبر است."})
        event = get_object_or_404(Event, pk=event_id, status__in=states.PUBLIC)
        discount = find_discount(event, str(request.data.get("code", "")))
        return Response({"code": discount.code, "type": discount.discount_type,
                         "value": discount.discount_value})


class MyTicketsView(generics.ListAPIView):
    serializer_class = TicketSerializer

    def get_queryset(self):
        return Ticket.objects.filter(attendee=self.request.user).select_related("event", "ticket_type")


class TicketDetailView(generics.RetrieveAPIView):
    """Only the holder may see the QR: staff must never be able to copy it."""
    serializer_class = TicketDetailSerializer

    def get_queryset(self):
        return Ticket.objects.filter(Q(attendee=self.request.user)).select_related("event", "ticket_type")
