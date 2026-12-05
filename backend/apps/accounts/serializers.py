from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from apps.common.validators import validate_image_size

from .models import User


def check_password_strength(password, user=None):
    try:
        validate_password(password, user)
    except DjangoValidationError as exc:
        raise serializers.ValidationError({"password": exc.messages})


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("این ایمیل قبلاً ثبت شده است.")
        return value

    def validate(self, data):
        check_password_strength(data["password"], User(email=data["email"]))
        return data

    def create(self, data):
        return User.objects.create_user(**data)


class LoginSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        attrs[self.username_field] = attrs[self.username_field].strip().lower()
        return super().validate(attrs)


class MeSerializer(serializers.ModelSerializer):
    memberships = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id", "email", "first_name", "last_name", "phone_number", "profile_image",
            "bio", "company", "job_title", "city", "website",
            "email_verified", "is_superuser", "memberships",
        ]
        read_only_fields = ["email", "email_verified", "is_superuser"]

    def validate_profile_image(self, value):
        return validate_image_size(value)

    def get_memberships(self, user):
        rows = user.memberships.filter(is_active=True).select_related("organization")
        return [
            {"organization": m.organization_id, "name": m.organization.name, "role": m.role}
            for m in rows
        ]
