from django.conf import settings
from rest_framework import serializers


def validate_image_size(file):
    if file and file.size > settings.MAX_IMAGE_MB * 1024 * 1024:
        raise serializers.ValidationError(f"حجم تصویر باید کمتر از {settings.MAX_IMAGE_MB} مگابایت باشد.")
    return file
