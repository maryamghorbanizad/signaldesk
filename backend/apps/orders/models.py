import secrets

from django.conf import settings
from django.db import models
from django.utils import timezone


def new_order_number():
    return "SD-" + secrets.token_hex(6).upper()


class Order(models.Model):
    STATUSES = [(s, s) for s in ("pending", "paid", "failed", "cancelled", "refunded", "expired")]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="orders")
    event = models.ForeignKey("events.Event", on_delete=models.PROTECT, related_name="orders")
    order_number = models.CharField(max_length=20, unique=True, default=new_order_number)
    discount_code = models.ForeignKey("tickets.DiscountCode", null=True, blank=True, on_delete=models.SET_NULL)
    subtotal = models.PositiveBigIntegerField(default=0)
    discount_amount = models.PositiveBigIntegerField(default=0)
    total_amount = models.PositiveBigIntegerField(default=0)
    status = models.CharField(max_length=10, choices=STATUSES, default="pending", db_index=True)
    expires_at = models.DateTimeField()
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]

    @property
    def current_status(self):
        if self.status == "pending" and self.expires_at <= timezone.now():
            return "expired"
        return self.status


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    ticket_type = models.ForeignKey("tickets.TicketType", on_delete=models.PROTECT, related_name="order_items")
    quantity = models.PositiveIntegerField()
    unit_price = models.PositiveBigIntegerField()
    total_price = models.PositiveBigIntegerField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["order", "ticket_type"], name="one_line_per_type")]
