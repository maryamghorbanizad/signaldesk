import csv
from datetime import timedelta

from django.db.models import Count, Sum
from django.db.models.functions import TruncDate
from django.http import HttpResponse
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.events.models import Event, EventView
from apps.orders.models import Order, OrderItem
from apps.organizations.access import org_ids_for
from apps.organizations.models import Organization
from apps.tickets.models import DiscountCode, Ticket

from .scoring import csv_safe


def scoped_events(request, capability="finance"):
    """Events whose numbers the caller may see, optionally narrowed by ?organization= / ?event=."""
    events = Event.objects.filter(organization_id__in=org_ids_for(request.user, capability))
    for param, field in (("organization", "organization_id"), ("event", "pk")):
        value = request.query_params.get(param)
        if value:
            if not value.isdigit():
                raise ValidationError({param: "invalid"})
            events = events.filter(**{field: value})
    return events


class OverviewView(APIView):
    def get(self, request):
        events = scoped_events(request)
        now = timezone.now()
        paid = Order.objects.filter(event__in=events, status="paid")
        tickets = Ticket.objects.filter(event__in=events).exclude(status="cancelled")
        sold = tickets.count()
        inside = tickets.filter(status="used").count()
        capacity = events.exclude(status__in=["cancelled", "draft"]).aggregate(n=Sum("capacity"))["n"] or 0
        views = EventView.objects.filter(event__in=events).values("visitor_key", "event").distinct().count()
        buyers = paid.values("user", "event").distinct().count()

        since = timezone.localdate() - timedelta(days=29)
        by_day = {row["day"]: row for row in paid.filter(paid_at__date__gte=since)
                  .annotate(day=TruncDate("paid_at")).values("day")
                  .annotate(revenue=Sum("total_amount"), orders=Count("id"))}
        series = []
        for offset in range(30):
            day = since + timedelta(days=offset)
            row = by_day.get(day, {})
            series.append({"date": day, "revenue": row.get("revenue", 0), "orders": row.get("orders", 0)})

        return Response({
            "events": events.count(),
            "active_events": events.filter(status="published", end_datetime__gte=now).count(),
            "tickets_sold": sold,
            "revenue": paid.aggregate(n=Sum("total_amount"))["n"] or 0,
            "orders": paid.count(),
            "registrants": tickets.values("attendee").distinct().count(),
            "checked_in": inside,
            "attendance_rate": round(inside * 100 / sold, 1) if sold else 0,
            "fill_rate": round(sold * 100 / capacity, 1) if capacity else 0,
            "conversion_rate": round(min(buyers * 100 / views, 100), 1) if views else 0,
            "sales_by_day": series,
            "ticket_types": list(
                OrderItem.objects.filter(order__in=paid).values("ticket_type__name")
                .annotate(quantity=Sum("quantity"), revenue=Sum("total_price")).order_by("-quantity")[:6]),
            "latest_orders": [
                {"number": o.order_number, "event": o.event.title, "total": o.total_amount, "at": o.paid_at}
                for o in paid.select_related("event")[:6]],
            "upcoming": list(events.filter(start_datetime__gte=now, status="published")
                             .order_by("start_datetime").values("id", "title", "start_datetime", "capacity")[:5]),
            "discounts": list(DiscountCode.objects.filter(
                organization_id__in=org_ids_for(request.user, "finance")).values("code", "used_count")),
        })


class AttendeesView(APIView):
    def get(self, request):
        tickets = (Ticket.objects.filter(event__in=scoped_events(request, "attendees"))
                   .select_related("attendee", "event", "ticket_type")[:500])
        return Response([
            {"code": t.unique_code, "name": t.attendee.get_full_name(), "email": t.attendee.email,
             "event": t.event.title, "type": t.ticket_type.name, "status": t.status} for t in tickets])


class ExportView(APIView):
    def get(self, request):
        tickets = (Ticket.objects.filter(event__in=scoped_events(request, "attendees"))
                   .select_related("attendee", "event", "ticket_type"))
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="attendees.csv"'
        response.write("﻿")  # lets Excel read Persian text
        writer = csv.writer(response)
        writer.writerow(["code", "name", "email", "event", "ticket_type", "status"])
        for t in tickets.iterator():
            writer.writerow([csv_safe(v) for v in (
                t.unique_code, t.attendee.get_full_name(), t.attendee.email, t.event.title,
                t.ticket_type.name, t.status)])
        return response


class AdminOverviewView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        paid = Order.objects.filter(status="paid")
        return Response({
            "users": User.objects.count(),
            "organizations": Organization.objects.count(),
            "published_events": Event.objects.filter(status="published").count(),
            "orders": paid.count(),
            "volume": paid.aggregate(n=Sum("total_amount"))["n"] or 0,
            "top_categories": list(Event.objects.values("category").annotate(n=Count("id")).order_by("-n")[:5]),
            "most_viewed": list(Event.objects.annotate(n=Count("views")).order_by("-n").values("title", "n")[:5]),
            "active_organizers": list(Organization.objects.annotate(n=Count("events"))
                                      .order_by("-n").values("name", "n")[:5]),
        })
