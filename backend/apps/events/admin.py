from django.contrib import admin

from .models import Event


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("title", "organization", "status", "start_datetime", "is_featured", "popularity_score")
    list_filter = ("status", "category", "is_featured")
    search_fields = ("title",)
    actions = ["approve"]

    @admin.action(description="تأیید و انتشار رویدادهای در انتظار")
    def approve(self, request, queryset):
        queryset.filter(status="pending").update(status="published")
