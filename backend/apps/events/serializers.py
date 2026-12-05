from django.db.models import Sum
from rest_framework import serializers

from apps.common.validators import validate_image_size
from apps.organizations.access import can
from apps.organizations.serializers import PublicOrganizationSerializer

from .models import Event


class EventListSerializer(serializers.ModelSerializer):
    organization_name = serializers.CharField(source="organization.name", read_only=True)
    status = serializers.CharField(source="current_status", read_only=True)
    min_price = serializers.SerializerMethodField()
    remaining = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = ["id", "title", "slug", "category", "event_type", "cover_image", "start_datetime",
                  "city", "venue_name", "status", "organization", "organization_name",
                  "min_price", "remaining", "capacity", "popularity_score", "is_featured"]

    def get_min_price(self, event):
        prices = [t.price for t in event.ticket_types.all() if t.is_active]
        return min(prices) if prices else None

    def get_remaining(self, event):
        return max(event.capacity - sum(t.sold_count for t in event.ticket_types.all()), 0)


class EventDetailSerializer(EventListSerializer):
    organizer = PublicOrganizationSerializer(source="organization", read_only=True)
    online_url = serializers.SerializerMethodField()
    can_manage = serializers.SerializerMethodField()

    class Meta(EventListSerializer.Meta):
        fields = EventListSerializer.Meta.fields + [
            "description", "end_datetime", "registration_deadline", "address",
            "latitude", "longitude", "online_url", "organizer", "can_manage"]

    def get_online_url(self, event):
        """The meeting link is visible only to ticket holders and the organizing team."""
        user = self.context["request"].user
        if not user.is_authenticated:
            return None
        allowed = event.tickets.filter(attendee=user, status__in=["valid", "used"]).exists()
        return event.online_url if allowed or can(user, event.organization_id, "events") else None

    def get_can_manage(self, event):
        return can(self.context["request"].user, event.organization_id, "events")


class EventWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Event
        fields = ["id", "organization", "title", "description", "category", "event_type", "cover_image",
                  "start_datetime", "end_datetime", "registration_deadline", "city", "venue_name",
                  "address", "latitude", "longitude", "online_url", "capacity", "status"]
        read_only_fields = ["status"]

    def validate_cover_image(self, value):
        return validate_image_size(value)

    def validate(self, data):
        def value(name):
            return data.get(name, getattr(self.instance, name, None))

        if self.instance and "organization" in data and data["organization"] != self.instance.organization:
            raise serializers.ValidationError({"organization": "سازمان رویداد قابل تغییر نیست."})
        if value("end_datetime") <= value("start_datetime"):
            raise serializers.ValidationError({"end_datetime": "پایان باید بعد از شروع باشد."})
        deadline = value("registration_deadline")
        if deadline and deadline > value("end_datetime"):
            raise serializers.ValidationError({"registration_deadline": "مهلت ثبت‌نام بعد از پایان رویداد است."})
        for name, limit in (("latitude", 90), ("longitude", 180)):
            number = value(name)
            if number is not None and abs(number) > limit:
                raise serializers.ValidationError({name: "مختصات نامعتبر است."})
        if self.instance:
            sold = self.instance.ticket_types.aggregate(n=Sum("sold_count"))["n"] or 0
            if value("capacity") < sold:
                raise serializers.ValidationError({"capacity": f"{sold} بلیت فروخته شده است."})
        return data
