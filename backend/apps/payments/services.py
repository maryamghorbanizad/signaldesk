import secrets

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.orders.models import Order
from apps.orders.services import can_still_fulfil, fulfil, lock_event

from .models import Payment, Refund


def initiate(order):
    if order.current_status != "pending":
        raise ValidationError({"detail": "این سفارش قابل پرداخت نیست."})
    existing = order.payments.filter(status="initiated").first()
    return existing or Payment.objects.create(
        order=order, amount=order.total_amount, authority=secrets.token_urlsafe(24))


def record_refund(payment, reason):
    """The mock gateway returns money instantly; a real gateway call belongs here."""
    Refund.objects.get_or_create(payment=payment, defaults={"amount": payment.amount, "reason": reason})
    payment.status = "refunded"
    payment.save(update_fields=["status"])


@transaction.atomic
def process_result(authority, success, transaction_id=""):
    """Idempotent: a repeated callback returns the stored result and does nothing."""
    event_id = Payment.objects.values_list("order__event_id", flat=True).get(authority=authority)
    lock_event(event_id)
    payment = Payment.objects.select_for_update().get(authority=authority)
    if payment.status != "initiated":
        return payment
    order = Order.objects.select_for_update().select_related("event", "user").get(pk=payment.order_id)

    if not success:
        payment.status = "failed"
        payment.save(update_fields=["status"])
        return payment

    payment.status = "success"
    payment.transaction_id = transaction_id or "MOCK-" + secrets.token_hex(6).upper()
    payment.paid_at = timezone.now()
    payment.save(update_fields=["status", "transaction_id", "paid_at"])

    still_ok = order.status == "pending" and (order.expires_at > timezone.now() or can_still_fulfil(order))
    if still_ok:
        fulfil(order)
    else:
        record_refund(payment, "سفارش دیگر قابل تکمیل نبود")
        if order.status == "pending":
            order.status = "expired"
            order.save(update_fields=["status"])
    return payment
