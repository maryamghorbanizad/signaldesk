from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils.crypto import get_random_string
from django.utils.text import slugify
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.accounts.models import User
from apps.common.models import audit

from . import roles
from .access import org_ids_for, require
from .models import Organization, OrganizationMember
from .serializers import (AddMemberSerializer, MemberSerializer, OrganizationSerializer,
                          PublicOrganizationSerializer)


class OrganizationViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin,
                          mixins.UpdateModelMixin, viewsets.GenericViewSet):
    serializer_class = OrganizationSerializer
    http_method_names = ["get", "post", "patch", "delete"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Organization.objects.none()
        if self.request.user.is_superuser:
            return Organization.objects.all()
        return Organization.objects.filter(pk__in=org_ids_for(self.request.user))

    @transaction.atomic
    def perform_create(self, serializer):
        base = slugify(serializer.validated_data["name"], allow_unicode=True) or "org"
        slug = f"{base[:150]}-{get_random_string(6).lower()}"
        org = serializer.save(owner=self.request.user, slug=slug)
        OrganizationMember.objects.create(organization=org, user=self.request.user, role=roles.OWNER)

    def perform_update(self, serializer):
        require(self.request.user, serializer.instance.pk, "team")
        serializer.save()

    @action(detail=True, methods=["get"], permission_classes=[AllowAny])
    def public(self, request, pk=None):
        org = get_object_or_404(Organization, pk=pk)
        return Response(PublicOrganizationSerializer(org, context={"request": request}).data)

    @action(detail=True, methods=["get", "post"])
    def members(self, request, pk=None):
        org = self.get_object()
        require(request.user, org.pk, "team")
        if request.method == "GET":
            rows = org.members.filter(is_active=True).select_related("user")
            return Response(MemberSerializer(rows, many=True).data)
        data = AddMemberSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        user = User.objects.filter(email__iexact=data.validated_data["email"]).first()
        if not user:
            return Response({"detail": "کاربری با این ایمیل ثبت‌نام نکرده است."}, status=400)
        if user.pk == org.owner_id:
            return Response({"detail": "نقش مالک قابل تغییر نیست."}, status=400)
        member, _ = OrganizationMember.objects.update_or_create(
            organization=org, user=user,
            defaults={"role": data.validated_data["role"], "is_active": True})
        audit(request.user, "member.set", f"org:{org.pk}", user=user.pk, role=member.role)
        return Response(MemberSerializer(member).data, status=201)

    @action(detail=True, methods=["delete"], url_path=r"members/(?P<user_id>\d+)")
    def remove_member(self, request, pk=None, user_id=None):
        org = self.get_object()
        require(request.user, org.pk, "team")
        if int(user_id) == org.owner_id:
            return Response({"detail": "مالک سازمان حذف نمی‌شود."}, status=400)
        get_object_or_404(OrganizationMember, organization=org, user_id=user_id).delete()
        audit(request.user, "member.remove", f"org:{org.pk}", user=int(user_id))
        return Response(status=204)
