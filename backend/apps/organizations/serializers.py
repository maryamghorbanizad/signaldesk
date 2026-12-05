from rest_framework import serializers

from apps.common.validators import validate_image_size

from . import roles
from .models import Organization, OrganizationMember


class OrganizationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Organization
        fields = ["id", "name", "slug", "logo", "description", "email", "phone", "website", "address", "created_at"]
        read_only_fields = ["slug", "created_at"]

    def validate_logo(self, value):
        return validate_image_size(value)


class PublicOrganizationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Organization
        fields = ["id", "name", "slug", "logo", "description", "website"]


class MemberSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)
    name = serializers.CharField(source="user.get_full_name", read_only=True)
    user_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = OrganizationMember
        fields = ["user_id", "email", "name", "role", "joined_at"]


class AddMemberSerializer(serializers.Serializer):
    email = serializers.EmailField()
    role = serializers.ChoiceField(choices=[r for r in roles.ROLES if r != roles.OWNER])
