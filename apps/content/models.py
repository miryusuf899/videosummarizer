from django.db import models
from django.contrib.auth import get_user_model
import uuid

User = get_user_model()

class ContentLink(models.Model):
    class SourceType(models.TextChoices):
        YOUTUBE = "youtube", "YouTube"
        TIKTOK = "tiktok", "TikTok"
        INSTAGRAM = "instagram", "Instagram"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PROCESSING = "processing", "Processing"
        DONE = "done", "Done"
        FAILED = "failed", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="content_links")
    url = models.URLField(max_length=500)
    source_type = models.CharField(max_length=20, choices=SourceType.choices)
    title = models.CharField(max_length=500, blank=True)
    thumbnail = models.URLField(blank=True)
    duration = models.PositiveIntegerField(null=True, blank=True)
    extracted_text = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "content_links"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.source_type}: {self.url}"
