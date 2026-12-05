from rest_framework import serializers

from .models import Order, OrderItem


class OrderItemSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source="ticket_type.name", read_only=True)

    class Meta:
        model = OrderItem
        fields = ["ticket_type", "name", "quantity", "unit_price", "total_price"]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    status = serializers.CharField(source="current_status", read_only=True)
    event_title = serializers.CharField(source="event.title", read_only=True)

    class Meta:
        model = Order
        fields = ["id", "order_number", "event", "event_title", "subtotal", "discount_amount",
                  "total_amount", "status", "expires_at", "created_at", "items"]


class LineSerializer(serializers.Serializer):
    ticket_type = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1, max_value=20)


class CreateOrderSerializer(serializers.Serializer):
    event = serializers.IntegerField()
    items = LineSerializer(many=True, allow_empty=False)
    discount_code = serializers.CharField(required=False, allow_blank=True, max_length=30)

    def validate_items(self, rows):
        if len({r["ticket_type"] for r in rows}) != len(rows):
            raise serializers.ValidationError("هر نوع بلیت فقط یک بار.")
        return rows
