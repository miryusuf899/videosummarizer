from django.db import models
from django.contrib.auth import get_user_model
import uuid

User = get_user_model()

class Summary(models.Model):
    class SummaryType(models.TextChoices):
        SHORT = "short", "Short"
        DETAILED = "detailed", "Detailed"
        BULLETS = "bullets", "Bullet Points"
        INSIGHTS = "insights", "Key Insights"
        TIMELINE = "timeline", "Timeline"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PROCESSING = "processing", "Processing"
        DONE = "done", "Done"
        FAILED = "failed", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="summaries")
    content_link = models.ForeignKey("content.ContentLink", on_delete=models.SET_NULL, null=True, blank=True, related_name="summaries")
    uploaded_file = models.ForeignKey("files.UploadedFile", on_delete=models.SET_NULL, null=True, blank=True, related_name="summaries")
    summary_type = models.CharField(max_length=20, choices=SummaryType.choices, default=SummaryType.SHORT)
    input_language = models.CharField(max_length=10, blank=True)
    output_language = models.CharField(max_length=10, default="en")
    original_text = models.TextField(blank=True)
    short_summary = models.TextField(blank=True)
    detailed_summary = models.TextField(blank=True)
    key_points = models.JSONField(default=list)
    insights = models.JSONField(default=list)
    timeline = models.JSONField(default=list)
    ai_provider_used = models.CharField(max_length=50, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "summaries"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Summary {self.id} by {self.user.email}"
