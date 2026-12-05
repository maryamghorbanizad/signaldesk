import json

from django.conf import settings
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.orders.models import Order

from . import services, signature
from .models import Payment, WebhookEvent


def summary(payment):
    payment.order.refresh_from_db()
    return {"authority": payment.authority, "status": payment.status, "amount": payment.amount,
            "order": payment.order_id, "order_status": payment.order.current_status,
            "mock": payment.gateway == "mock"}


class InitiateView(APIView):
    def post(self, request):
        order_id = str(request.data.get("order", ""))
        if not order_id.isdigit():
            return Response({"detail": "سفارش نامعتبر است."}, status=400)
        order = get_object_or_404(Order, pk=order_id, user=request.user)
        return Response(summary(services.initiate(order)), status=201)


class MockVerifyView(APIView):
    """Demo gateway only. With a real gateway, the result must come from the gateway itself."""

    def post(self, request):
        if not settings.PAYMENT_MOCK_ENABLED:
            return Response({"detail": "پرداخت آزمایشی غیرفعال است."}, status=403)
        payment = get_object_or_404(Payment, authority=str(request.data.get("authority", "")),
                                    order__user=request.user, gateway="mock")
        success = request.data.get("success") is True
        return Response(summary(services.process_result(payment.authority, success)))


class WebhookView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        body = request.body
        if not signature.verify(settings.PAYMENT_WEBHOOK_SECRET, body, request.headers.get("X-Signature", "")):
            return Response({"detail": "invalid signature"}, status=403)
        try:
            data = json.loads(body)
            event_id, authority = str(data["id"]), str(data["authority"])
            success, amount = data["success"] is True, int(data["amount"])
        except (ValueError, KeyError, TypeError):
            return Response({"detail": "bad payload"}, status=400)
        payment = get_object_or_404(Payment, authority=authority)
        if success and amount != payment.amount:
            return Response({"detail": "amount mismatch"}, status=400)
        try:
            with transaction.atomic():
                WebhookEvent.objects.create(provider=payment.gateway, external_id=event_id, payload=data)
                services.process_result(authority, success, str(data.get("transaction_id", "")))
        except IntegrityError:
            return Response({"detail": "already processed"})
        return Response({"detail": "ok"})
