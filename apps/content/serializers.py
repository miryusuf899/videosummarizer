from rest_framework import serializers
from .models import ContentLink


class ContentLinkSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContentLink
        fields = ["id", "url", "source_type", "title", "thumbnail", "duration", "status", "error_message", "created_at"]
        read_only_fields = ["id", "source_type", "title", "thumbnail", "duration", "status", "error_message", "created_at"]


class ContentLinkCreateSerializer(serializers.Serializer):
    url = serializers.URLField()

    def validate_url(self, value):
        if not any(x in value for x in ["youtube.com", "youtu.be", "tiktok.com", "instagram.com"]):
            raise serializers.ValidationError("URL must be from YouTube, TikTok, or Instagram")
        return value
