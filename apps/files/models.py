from django.db import models
from django.contrib.auth import get_user_model
import uuid

User = get_user_model()

class UploadedFile(models.Model):
    class FileType(models.TextChoices):
        VIDEO = "video", "Video"
        IMAGE = "image", "Image"
        PDF = "pdf", "PDF"
        DOCX = "docx", "Word Document"
        XLSX = "xlsx", "Excel"
        TXT = "txt", "Text"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PROCESSING = "processing", "Processing"
        DONE = "done", "Done"
        FAILED = "failed", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="files")
    file = models.FileField(upload_to="uploads/%Y/%m/%d/")
    original_name = models.CharField(max_length=255)
    file_type = models.CharField(max_length=20, choices=FileType.choices)
    mime_type = models.CharField(max_length=100)
    size = models.PositiveBigIntegerField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    extracted_text = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "uploaded_files"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.original_name} ({self.user.email})"
