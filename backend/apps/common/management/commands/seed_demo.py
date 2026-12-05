from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.accounts.models import User
from apps.analytics.services import refresh_popularity
from apps.events.models import Event
from apps.orders.models import Order
from apps.orders.services import create_order
from apps.organizations.models import Organization, OrganizationMember
from apps.payments.services import initiate, process_result
from apps.tickets.models import DiscountCode, TicketType

PASSWORD = "Demo-pass-1405"


def user(email, first, last, **extra):
    existing = User.objects.filter(email=email).first()
    return existing or User.objects.create_user(email, PASSWORD, first_name=first, last_name=last,
                                                email_verified=True, **extra)


class Command(BaseCommand):
    help = "Create demo accounts, events and sales (DEBUG only)."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("seed_demo runs only with DEBUG=1")
        if Organization.objects.filter(slug="signal-lab").exists():
            self.stdout.write("demo data already exists")
            return
        settings.RESEND_API_KEY = ""  # never mail the made-up addresses

        admin = user("admin@demo.test", "مدیر", "سامانه", is_staff=True, is_superuser=True)
        organizer = user("organizer@demo.test", "مریم", "برگزارکننده")
        staff = user("staff@demo.test", "علی", "پذیرش")
        buyers = [user(f"guest{i}@demo.test", "مهمان", str(i)) for i in range(1, 13)]
        user("attendee@demo.test", "سارا", "احمدی")

        org = Organization.objects.create(name="Signal Lab", slug="signal-lab", owner=organizer,
                                          description="برگزارکننده نمونه برای دمو")
        OrganizationMember.objects.create(organization=org, user=organizer, role="owner")
        OrganizationMember.objects.create(organization=org, user=staff, role="checkin")
        DiscountCode.objects.create(organization=org, code="WELCOME20", discount_type="percent",
                                    discount_value=20, usage_limit=100)

        now = timezone.now()
        samples = [
            ("همایش فناوری شیراز", "technology", "شیراز", 5, True),
            ("کارگاه عملی Django", "workshop", "شیراز", 12, True),
            ("نشست استارتاپی پاییز", "startup", "تهران", 20, False),
            ("شب موسیقی و هنر", "music", "اصفهان", 30, False),
        ]
        for index, (title, category, city, days, featured) in enumerate(samples):
            event = Event.objects.create(
                organization=org, title=title, slug=f"demo-{index}", category=category, city=city,
                description="این یک رویداد نمونه برای نمایش امکانات SignalDesk است.",
                venue_name="سالن اصلی", address=city, latitude=29.5918, longitude=52.5837,
                start_datetime=now + timedelta(days=days), end_datetime=now + timedelta(days=days, hours=6),
                capacity=400, status="published", is_featured=featured)
            regular = TicketType.objects.create(event=event, name="Regular", price=500_000, capacity=200)
            TicketType.objects.create(event=event, name="VIP", price=1_000_000, capacity=50)
            TicketType.objects.create(event=event, name="Free", price=0, capacity=50, max_per_user=1)
            for number, buyer in enumerate(buyers[: 12 - index * 2]):
                order = create_order(buyer, event.pk, {regular.pk: 1 + number % 3})
                process_result(initiate(order).authority, True)
                paid_at = now - timedelta(days=(number * 2 + index) % 25)
                Order.objects.filter(pk=order.pk).update(paid_at=paid_at, created_at=paid_at)
        refresh_popularity()
        self.stdout.write(self.style.SUCCESS(
            f"password for all demo accounts: {PASSWORD}\n"
            f"{admin.email} / {organizer.email} / {staff.email} / attendee@demo.test"))
