"""Order lifecycle.

Every function that changes stock first locks the Event row, so all stock changes for one
event run one after another and the last ticket cannot be sold twice.
Lock order is always: event -> discount / order -> payment.
"""
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.db.models import F, Sum
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.events import states
from apps.events.models import Event
from apps.notifications.services import notify
from apps.tickets.models import DiscountCode, Ticket, TicketType

from .models import Order, OrderItem
from .pricing import available, discount_amount


def fail(message):
    raise ValidationError({"detail": message})


def _live_holds():
    return OrderItem.objects.filter(order__status="pending", order__expires_at__gt=timezone.now())


def reserved_quantity(ticket_type=None, event=None, exclude_order=None):
    rows = _live_holds()
    if ticket_type:
        rows = rows.filter(ticket_type=ticket_type)
    if event:
        rows = rows.filter(order__event=event)
    if exclude_order:
        rows = rows.exclude(order=exclude_order)
    return rows.aggregate(n=Sum("quantity"))["n"] or 0


def _sold_in_event(event):
    return event.ticket_types.aggregate(n=Sum("sold_count"))["n"] or 0


def find_discount(event, code, lock=False):
    rows = DiscountCode.objects.select_for_update() if lock else DiscountCode.objects
    discount = rows.filter(organization_id=event.organization_id, code=code.strip().upper(),
                           is_active=True).first()
    if not discount or (discount.expires_at and discount.expires_at <= timezone.now()):
        fail("کد تخفیف معتبر نیست.")
    if discount.usage_limit is not None:
        held = Order.objects.filter(discount_code=discount, status="pending",
                                    expires_at__gt=timezone.now()).count()
        if discount.used_count + held >= discount.usage_limit:
            fail("ظرفیت استفاده از این کد تمام شده است.")
    return discount


def lock_event(event_id):
    return Event.objects.select_for_update().get(pk=event_id)


@transaction.atomic
def create_order(user, event_id, items, code=""):
    """items = {ticket_type_id: quantity}"""
    event = lock_event(event_id)
    now = timezone.now()
    if event.status != states.PUBLISHED or event.end_datetime <= now:
        fail("فروش این رویداد فعال نیست.")
    if event.registration_deadline and event.registration_deadline <= now:
        fail("مهلت ثبت‌نام تمام شده است.")

    types = {t.pk: t for t in TicketType.objects.filter(event=event, pk__in=items, is_active=True)}
    if len(types) != len(items):
        fail("نوع بلیت نامعتبر است.")

    total_quantity = sum(items.values())
    if total_quantity > available(event.capacity, _sold_in_event(event), reserved_quantity(event=event)):
        fail("ظرفیت رویداد کافی نیست.")

    lines = []
    for type_id, quantity in items.items():
        t = types[type_id]
        if (t.sale_start and now < t.sale_start) or (t.sale_end and now > t.sale_end):
            fail(f"فروش بلیت «{t.name}» در این زمان باز نیست.")
        if quantity > available(t.capacity, t.sold_count, reserved_quantity(ticket_type=t)):
            fail(f"ظرفیت بلیت «{t.name}» کافی نیست.")
        owned = Ticket.objects.filter(attendee=user, ticket_type=t).exclude(status="cancelled").count()
        holding = _live_holds().filter(ticket_type=t, order__user=user).aggregate(n=Sum("quantity"))["n"] or 0
        if owned + holding + quantity > t.max_per_user:
            fail(f"سقف خرید بلیت «{t.name}» برای هر کاربر {t.max_per_user} عدد است.")
        lines.append((t, quantity))

    subtotal = sum(t.price * q for t, q in lines)
    discount = find_discount(event, code, lock=True) if code else None
    off = discount_amount(subtotal, discount.discount_type, discount.discount_value) if discount else 0

    order = Order.objects.create(
        user=user, event=event, discount_code=discount, subtotal=subtotal, discount_amount=off,
        total_amount=subtotal - off, expires_at=now + timedelta(minutes=settings.ORDER_HOLD_MINUTES))
    OrderItem.objects.bulk_create([
        OrderItem(order=order, ticket_type=t, quantity=q, unit_price=t.price, total_price=t.price * q)
        for t, q in lines])

    if order.total_amount == 0:
        fulfil(order)
    return order


def can_still_fulfil(order):
    """Used when money arrives after the hold expired. Caller holds the event lock."""
    event = order.event
    if event.status != states.PUBLISHED or event.end_datetime <= timezone.now():
        return False
    items = list(order.items.select_related("ticket_type"))
    held = reserved_quantity(event=event, exclude_order=order)
    if sum(i.quantity for i in items) > available(event.capacity, _sold_in_event(event), held):
        return False
    return all(
        i.quantity <= available(i.ticket_type.capacity, i.ticket_type.sold_count,
                                reserved_quantity(ticket_type=i.ticket_type, exclude_order=order))
        for i in items)


def fulfil(order):
    """Mark paid and issue tickets. Caller is inside a transaction holding the event lock."""
    order.status = "paid"
    order.paid_at = timezone.now()
    order.save(update_fields=["status", "paid_at"])
    for item in order.items.all():
        TicketType.objects.filter(pk=item.ticket_type_id).update(sold_count=F("sold_count") + item.quantity)
        Ticket.objects.bulk_create([
            Ticket(event_id=order.event_id, ticket_type_id=item.ticket_type_id, order_item=item,
                   attendee_id=order.user_id)
            for _ in range(item.quantity)])
    if order.discount_code_id:
        DiscountCode.objects.filter(pk=order.discount_code_id).update(used_count=F("used_count") + 1)
    notify(order.user, "خرید بلیت تأیید شد",
           f"سفارش {order.order_number} برای «{order.event.title}» ثبت شد. بلیت‌ها در پنل شماست:\n"
           f"{settings.FRONTEND_URL}/#/tickets", "order", email=True)


def refund_order(order, reason):
    """Release stock of a paid order. Caller holds the event lock."""
    from apps.payments.services import record_refund

    tickets = Ticket.objects.filter(order_item__order=order).exclude(status="cancelled")
    for item in order.items.all():
        count = tickets.filter(order_item=item).count()
        TicketType.objects.filter(pk=item.ticket_type_id).update(sold_count=F("sold_count") - count)
    tickets.update(status="cancelled")
    if order.discount_code_id:
        DiscountCode.objects.filter(pk=order.discount_code_id, used_count__gt=0).update(
            used_count=F("used_count") - 1)
    payment = order.payments.filter(status="success").first()
    if payment:
        record_refund(payment, reason)
    order.status = "refunded" if payment else "cancelled"
    order.save(update_fields=["status"])


@transaction.atomic
def cancel_order(order):
    event = lock_event(order.event_id)
    order = Order.objects.select_for_update().get(pk=order.pk)
    if order.status == "pending":
        order.status = "cancelled"
        order.save(update_fields=["status"])
    elif order.status == "paid":
        if event.start_datetime - timezone.now() < timedelta(hours=24):
            fail("کمتر از ۲۴ ساعت تا رویداد مانده و لغو ممکن نیست.")
        if Ticket.objects.filter(order_item__order=order, status="used").exists():
            fail("بلیت استفاده‌شده قابل لغو نیست.")
        refund_order(order, "درخواست خریدار")
    else:
        fail("این سفارش قابل لغو نیست.")
    return order
