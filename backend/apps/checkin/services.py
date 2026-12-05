from django.db import transaction

from apps.tickets.models import Ticket

from .models import CheckIn

MESSAGES = {
    "valid": "بلیت معتبر است",
    "already_used": "قبلاً استفاده شده",
    "invalid": "بلیت نامعتبر است",
    "cancelled": "بلیت لغو شده",
    "unpaid": "پرداخت تأیید نشده",
}


def outcome(result, ticket=None):
    data = {"result": result, "message": MESSAGES[result]}
    if ticket:
        data.update(code=ticket.unique_code, type=ticket.ticket_type.name,
                    attendee=ticket.attendee.get_full_name() or ticket.attendee.email)
        entry = CheckIn.objects.filter(ticket=ticket).first()
        if entry:
            data["checked_at"] = entry.checked_at
    return data


@transaction.atomic
def check_in(event, staff, gate="", manual=False, **lookup):
    ticket = (Ticket.objects.select_related("ticket_type", "attendee", "order_item__order")
              .filter(event=event, **lookup).first())
    if not ticket:  # unknown token, or a ticket of another event
        return outcome("invalid")
    if ticket.status == "cancelled" or event.status == "cancelled":
        return outcome("cancelled", ticket)
    if ticket.order_item.order.status != "paid":
        return outcome("unpaid", ticket)
    # Conditional UPDATE: of two simultaneous scans only one changes a row.
    changed = Ticket.objects.filter(pk=ticket.pk, status="valid").update(status="used")
    if not changed:
        return outcome("already_used", ticket)
    CheckIn.objects.create(ticket=ticket, event=event, checked_by=staff, gate=gate, manual=manual)
    return outcome("valid", ticket)


def live_stats(event):
    total = event.tickets.exclude(status="cancelled").count()
    inside = event.checkins.count()
    recent = event.checkins.select_related("ticket__attendee", "ticket__ticket_type")[:8]
    return {
        "checked_in": inside,
        "total": total,
        "remaining": max(total - inside, 0),
        "rate": round(inside * 100 / total, 1) if total else 0,
        "recent": [{"attendee": c.ticket.attendee.get_full_name() or c.ticket.attendee.email,
                    "type": c.ticket.ticket_type.name, "at": c.checked_at} for c in recent],
    }
