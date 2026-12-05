import secrets

from django.conf import settings
from django.db import models

from apps.common.models import BaseModel


def new_qr_token():
    return secrets.token_urlsafe(32)


def new_ticket_code():
    return "TK-" + secrets.token_hex(5).upper()


class TicketType(BaseModel):
    event = models.ForeignKey("events.Event", on_delete=models.PROTECT, related_name="ticket_types")
    name = models.CharField(max_length=80)
    description = models.CharField(max_length=255, blank=True)
    price = models.PositiveBigIntegerField(help_text="تومان")
    capacity = models.PositiveIntegerField()
    sold_count = models.PositiveIntegerField(default=0)
    sale_start = models.DateTimeField(null=True, blank=True)
    sale_end = models.DateTimeField(null=True, blank=True)
    max_per_user = models.PositiveIntegerField(default=5)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["price", "pk"]
        constraints = [models.CheckConstraint(condition=models.Q(sold_count__lte=models.F("capacity")),
                                              name="no_oversell")]

    def __str__(self):
        return f"{self.event} / {self.name}"


class DiscountCode(BaseModel):
    organization = models.ForeignKey("organizations.Organization", on_delete=models.CASCADE, related_name="discounts")
    code = models.CharField(max_length=30)
    discount_type = models.CharField(max_length=10, choices=[("percent", "درصدی"), ("fixed", "مبلغ ثابت")])
    discount_value = models.PositiveBigIntegerField()
    usage_limit = models.PositiveIntegerField(null=True, blank=True)
    used_count = models.PositiveIntegerField(default=0)
    expires_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["organization", "code"], name="discount_unique")]


class Ticket(models.Model):
    STATUSES = [("valid", "معتبر"), ("used", "استفاده‌شده"), ("cancelled", "لغوشده")]

    event = models.ForeignKey("events.Event", on_delete=models.PROTECT, related_name="tickets")
    ticket_type = models.ForeignKey(TicketType, on_delete=models.PROTECT, related_name="tickets")
    order_item = models.ForeignKey("orders.OrderItem", on_delete=models.PROTECT, related_name="tickets")
    attendee = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="tickets")
    unique_code = models.CharField(max_length=20, unique=True, default=new_ticket_code)
    qr_token = models.CharField(max_length=64, unique=True, default=new_qr_token)
    status = models.CharField(max_length=10, choices=STATUSES, default="valid", db_index=True)
    issued_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-issued_at", "-pk"]
