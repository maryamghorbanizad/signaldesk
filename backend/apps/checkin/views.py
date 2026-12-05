from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.events.models import Event
from apps.organizations.access import org_ids_for, require

from .services import check_in, live_stats


class ScanSerializer(serializers.Serializer):
    event = serializers.IntegerField()
    token = serializers.CharField(max_length=100)
    gate = serializers.CharField(max_length=60, required=False, allow_blank=True)


class ManualSerializer(serializers.Serializer):
    event = serializers.IntegerField()
    code = serializers.CharField(max_length=20)
    gate = serializers.CharField(max_length=60, required=False, allow_blank=True)


def staffed_event(request, event_id):
    event = get_object_or_404(Event, pk=event_id)
    require(request.user, event.organization_id, "checkin")
    return event


class EventsForStaffView(APIView):
    def get(self, request):
        rows = Event.objects.filter(organization_id__in=org_ids_for(request.user, "checkin"),
                                    status__in=["published", "ongoing"]).order_by("start_datetime")
        return Response([{"id": e.pk, "title": e.title} for e in rows])


class ScanView(APIView):
    throttle_scope = "scan"

    def post(self, request):
        data = ScanSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        v = data.validated_data
        event = staffed_event(request, v["event"])
        return Response(check_in(event, request.user, v.get("gate", ""), qr_token=v["token"].strip()))


class ManualView(APIView):
    throttle_scope = "scan"

    def post(self, request):
        data = ManualSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        v = data.validated_data
        event = staffed_event(request, v["event"])
        return Response(check_in(event, request.user, v.get("gate", ""), manual=True,
                                 unique_code=v["code"].strip().upper()))


class LiveView(APIView):
    def get(self, request, event_id):
        return Response(live_stats(staffed_event(request, event_id)))
