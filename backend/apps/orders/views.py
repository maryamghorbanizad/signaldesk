from django.shortcuts import get_object_or_404
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.events.models import Event

from . import services
from .models import Order
from .serializers import CreateOrderSerializer, OrderSerializer


class OrderViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = OrderSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Order.objects.none()
        # Always scoped to the caller, so another user's order id returns 404.
        return (Order.objects.filter(user=self.request.user)
                .select_related("event").prefetch_related("items__ticket_type"))

    def create(self, request):
        data = CreateOrderSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        v = data.validated_data
        get_object_or_404(Event, pk=v["event"])
        order = services.create_order(
            request.user, v["event"], {r["ticket_type"]: r["quantity"] for r in v["items"]},
            v.get("discount_code", ""))
        return Response(OrderSerializer(order).data, status=201)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        return Response(OrderSerializer(services.cancel_order(self.get_object())).data)
