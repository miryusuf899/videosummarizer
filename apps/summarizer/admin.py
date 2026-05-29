from django.contrib import admin
from .models import Summary


@admin.register(Summary)
class SummaryAdmin(admin.ModelAdmin):
    list_display = ["id", "user", "summary_type", "status", "ai_provider_used", "created_at"]
    list_filter = ["summary_type", "status", "ai_provider_used"]
    search_fields = ["user__email"]
    readonly_fields = ["id", "created_at"]
