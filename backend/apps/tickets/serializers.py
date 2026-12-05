from rest_framework import serializers

from .models import DiscountCode, Ticket, TicketType
from .qr import qr_data_uri


class TicketTypeSerializer(serializers.ModelSerializer):
    remaining = serializers.SerializerMethodField()

    class Meta:
        model = TicketType
        fields = ["id", "name", "description", "price", "capacity", "sold_count", "remaining",
                  "sale_start", "sale_end", "max_per_user", "is_active"]
        read_only_fields = ["sold_count"]
        extra_kwargs = {"max_per_user": {"min_value": 1}, "capacity": {"min_value": 1}}

    def get_remaining(self, obj):
        from apps.orders.services import reserved_quantity

        return max(obj.capacity - obj.sold_count - reserved_quantity(ticket_type=obj), 0)

    def validate(self, data):
        start = data.get("sale_start", getattr(self.instance, "sale_start", None))
        end = data.get("sale_end", getattr(self.instance, "sale_end", None))
        if start and end and end <= start:
            raise serializers.ValidationError({"sale_end": "پایان فروش باید بعد از شروع باشد."})
        if self.instance and "capacity" in data and data["capacity"] < self.instance.sold_count:
            raise serializers.ValidationError({"capacity": "کمتر از تعداد فروخته‌شده است."})
        return data


class DiscountSerializer(serializers.ModelSerializer):
    class Meta:
        model = DiscountCode
        fields = ["id", "organization", "code", "discount_type", "discount_value", "usage_limit",
                  "used_count", "expires_at", "is_active"]
        read_only_fields = ["used_count"]

    def validate_code(self, value):
        return value.strip().upper()

    def validate(self, data):
        kind = data.get("discount_type", getattr(self.instance, "discount_type", None))
        amount = data.get("discount_value", getattr(self.instance, "discount_value", 0))
        if kind == "percent" and not 1 <= amount <= 100:
            raise serializers.ValidationError({"discount_value": "درصد باید بین ۱ تا ۱۰۰ باشد."})
        if self.instance and "organization" in data and data["organization"] != self.instance.organization:
            raise serializers.ValidationError({"organization": "قابل تغییر نیست."})
        return data


class TicketSerializer(serializers.ModelSerializer):
    event_title = serializers.CharField(source="event.title", read_only=True)
    event_start = serializers.DateTimeField(source="event.start_datetime", read_only=True)
    venue = serializers.CharField(source="event.venue_name", read_only=True)
    type_name = serializers.CharField(source="ticket_type.name", read_only=True)

    class Meta:
        model = Ticket
        fields = ["id", "unique_code", "status", "event", "event_title", "event_start", "venue",
                  "type_name", "issued_at"]


class TicketDetailSerializer(TicketSerializer):
    qr_image = serializers.SerializerMethodField()
    qr_token = serializers.CharField(read_only=True)

    class Meta(TicketSerializer.Meta):
        fields = TicketSerializer.Meta.fields + ["qr_image", "qr_token"]

    def get_qr_image(self, ticket):
        return qr_data_uri(ticket.qr_token)
