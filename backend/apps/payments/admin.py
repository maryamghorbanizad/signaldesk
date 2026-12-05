from django.contrib import admin

from .models import Payment, Refund


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("authority", "order", "amount", "status", "created_at")
    list_filter = ("status",)


admin.site.register(Refund)
