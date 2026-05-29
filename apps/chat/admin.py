from django.contrib import admin
from .models import ChatSession, ChatMessage


@admin.register(ChatSession)
class ChatSessionAdmin(admin.ModelAdmin):
    list_display = ["title", "user", "is_active", "created_at"]
    list_filter = ["is_active"]
    search_fields = ["title", "user__email"]


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ["session", "role", "ai_provider", "created_at"]
    list_filter = ["role", "ai_provider"]
