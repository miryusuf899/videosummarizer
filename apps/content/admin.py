from django.contrib import admin
from .models import ContentLink


@admin.register(ContentLink)
class ContentLinkAdmin(admin.ModelAdmin):
    list_display = ["url", "user", "source_type", "title", "status", "created_at"]
    list_filter = ["source_type", "status"]
    search_fields = ["url", "title", "user__email"]
    readonly_fields = ["id", "created_at", "extracted_text"]
