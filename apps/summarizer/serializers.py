"""
apps/summarizer/serializers.py
"""
from rest_framework import serializers
from .models import Summary


class SummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Summary
        fields = [
            "id",
            "summary_type",
            "input_language",
            "output_language",
            "short_summary",
            "detailed_summary",
            "key_points",
            "insights",
            "timeline",
            "ai_provider_used",
            "status",
            "error_message",
            "created_at",
        ]
        read_only_fields = fields


class SummaryCreateSerializer(serializers.Serializer):
    content_link_id = serializers.UUIDField(required=False, allow_null=True)
    uploaded_file_id = serializers.UUIDField(required=False, allow_null=True)
    summary_type = serializers.ChoiceField(
        choices=Summary.SummaryType.choices,
        default=Summary.SummaryType.SHORT,
    )
    output_language = serializers.CharField(max_length=10, default="en")

    def validate(self, attrs):
        if not attrs.get("content_link_id") and not attrs.get("uploaded_file_id"):
            raise serializers.ValidationError(
                "Either content_link_id or uploaded_file_id is required"
            )
        if attrs.get("content_link_id") and attrs.get("uploaded_file_id"):
            raise serializers.ValidationError(
                "Provide only one: content_link_id or uploaded_file_id"
            )
        return attrs
        return attrs
        return attrs
        return attrs