from django.conf import settings
from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.common.models import audit
from apps.notifications.services import notify

from . import states
from .models import Event


def set_status(event, new_status, actor):
    if not states.can_transition(event.current_status, new_status):
        raise ValidationError({"detail": f"تغییر وضعیت از {event.current_status} به {new_status} مجاز نیست."})
    event.status = new_status
    event.save(update_fields=["status", "updated_at"])
    audit(actor, f"event.{new_status}", f"event:{event.pk}")


def publish(event, actor):
    if not event.ticket_types.filter(is_active=True).exists():
        raise ValidationError({"detail": "قبل از انتشار حداقل یک نوع بلیت بسازید."})
    needs_approval = settings.REQUIRE_EVENT_APPROVAL and not actor.is_superuser
    set_status(event, states.PENDING if needs_approval else states.PUBLISHED, actor)


@transaction.atomic
def cancel(event, actor):
    from apps.orders.services import refund_order  # avoids a circular import

    event = Event.objects.select_for_update().get(pk=event.pk)
    set_status(event, states.CANCELLED, actor)
    for order in event.orders.filter(status="pending"):
        order.status = "cancelled"
        order.save(update_fields=["status"])
    for order in event.orders.filter(status="paid").select_related("user"):
        refund_order(order, "لغو رویداد")
        notify(order.user, "رویداد لغو شد", f"رویداد «{event.title}» لغو شد.", "cancelled", email=True)
    return event
