"""End-to-end API tests: python manage.py test tests"""
from datetime import timedelta

from django.core.cache import cache
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.events.models import Event
from apps.organizations.models import Organization, OrganizationMember
from apps.tickets.models import Ticket, TicketType


@override_settings(RESEND_API_KEY="", PAYMENT_MOCK_ENABLED=True)
class FlowTests(APITestCase):
    def setUp(self):
        cache.clear()  # throttle counters
        self.owner, self.buyer, self.other = [
            User.objects.create_user(f"{n}@t.test", "Strong-pass-123") for n in ("owner", "buyer", "other")]
        self.org = Organization.objects.create(name="A", slug="a", owner=self.owner)
        OrganizationMember.objects.create(organization=self.org, user=self.owner, role="owner")
        self.event = Event.objects.create(
            organization=self.org, title="E", slug="e", description="d", category="science", capacity=10,
            start_datetime=timezone.now() + timedelta(days=3),
            end_datetime=timezone.now() + timedelta(days=4), status="published")
        self.type = TicketType.objects.create(event=self.event, name="R", price=1000, capacity=1)

    def order(self, user):
        self.client.force_authenticate(user)
        return self.client.post("/api/v1/orders/", {
            "event": self.event.pk, "items": [{"ticket_type": self.type.pk, "quantity": 1}]}, format="json")

    def pay(self, order_id):
        authority = self.client.post("/api/v1/payments/initiate/", {"order": order_id}).data["authority"]
        body = {"authority": authority, "success": True}
        first = self.client.post("/api/v1/payments/verify/", body, format="json")
        second = self.client.post("/api/v1/payments/verify/", body, format="json")
        return first, second

    def test_last_ticket_is_reserved(self):
        self.assertEqual(self.order(self.buyer).status_code, 201)
        self.assertEqual(self.order(self.other).status_code, 400)

    def test_double_payment_issues_one_ticket_and_one_entry(self):
        first, second = self.pay(self.order(self.buyer).data["id"])
        self.assertEqual(first.data["order_status"], "paid")
        self.assertEqual(second.data["status"], "success")
        ticket = Ticket.objects.get()
        self.client.force_authenticate(self.owner)
        body = {"event": self.event.pk, "token": ticket.qr_token}
        results = [self.client.post("/api/v1/checkin/scan/", body).data["result"] for _ in range(2)]
        self.assertEqual(results, ["valid", "already_used"])
        bad = self.client.post("/api/v1/checkin/scan/", {"event": self.event.pk, "token": "nope"})
        self.assertEqual(bad.data["result"], "invalid")

    def test_other_users_cannot_see_or_manage(self):
        order_id = self.order(self.buyer).data["id"]
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(f"/api/v1/orders/{order_id}/").status_code, 404)
        self.assertEqual(self.client.patch(f"/api/v1/events/{self.event.pk}/", {"title": "x"}).status_code, 403)
        self.assertEqual(self.client.get(f"/api/v1/organizations/{self.org.pk}/").status_code, 404)
        self.assertEqual(self.client.get("/api/v1/analytics/overview/").data["revenue"], 0)
        scan = self.client.post("/api/v1/checkin/scan/", {"event": self.event.pk, "token": "x"})
        self.assertEqual(scan.status_code, 403)

    def test_cancel_paid_order_releases_stock(self):
        order_id = self.order(self.buyer).data["id"]
        self.pay(order_id)
        self.client.force_authenticate(self.buyer)
        response = self.client.post(f"/api/v1/orders/{order_id}/cancel/")
        self.assertEqual(response.data["status"], "refunded")
        self.type.refresh_from_db()
        self.assertEqual(self.type.sold_count, 0)
        self.assertEqual(Ticket.objects.get().status, "cancelled")

    def test_public_list_filters(self):
        self.client.force_authenticate(None)
        response = self.client.get("/api/v1/events/", {"price": "paid", "ordering": "price"})
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(self.client.get("/api/v1/events/", {"price": "free"}).data["count"], 0)
