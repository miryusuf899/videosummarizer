from rest_framework import serializers
from django.conf import settings
from .models import UploadedFile


class UploadedFileSerializer(serializers.ModelSerializer):
    class Meta:
        model = UploadedFile
        fields = ["id", "original_name", "file_type", "mime_type", "size", "status", "extracted_text", "error_message", "created_at"]
        read_only_fields = fields


class FileUploadSerializer(serializers.Serializer):
    file = serializers.FileField()

    def validate_file(self, value):
        max_size = getattr(settings, "MAX_UPLOAD_SIZE", 100 * 1024 * 1024)
        if value.size > max_size:
            raise serializers.ValidationError(f"File too large. Max size is {max_size // (1024*1024)}MB.")

        all_allowed = []
        for types in settings.ALLOWED_FILE_TYPES.values():
            all_allowed.extend(types)

        if value.content_type not in all_allowed:
            raise serializers.ValidationError(f"File type '{value.content_type}' is not allowed.")

        return value
