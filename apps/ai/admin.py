from django.contrib import admin
from .models import AIRequest


@admin.register(AIRequest)
class AIRequestAdmin(admin.ModelAdmin):
    list_display = ["user", "provider", "model", "status", "response_time_ms", "created_at"]
    list_filter = ["provider", "status"]
    search_fields = ["user__email"]
    readonly_fields = ["id", "created_at"]
