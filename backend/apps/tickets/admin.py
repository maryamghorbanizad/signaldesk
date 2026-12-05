from django.contrib import admin

from .models import DiscountCode, Ticket, TicketType


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("unique_code", "event", "attendee", "status", "issued_at")
    list_filter = ("status",)
    exclude = ("qr_token",)


admin.site.register(TicketType)
admin.site.register(DiscountCode)
