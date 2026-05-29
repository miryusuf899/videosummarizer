from rest_framework import permissions
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes
from django.shortcuts import get_object_or_404
from asgiref.sync import async_to_sync

from .models import ChatSession, ChatMessage
from .serializers import ChatSessionSerializer, ChatSessionDetailSerializer, SendMessageSerializer, ChatMessageSerializer
from utils.response import APIResponse
from utils.pagination import StandardPagination


class ChatSessionListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        tags=["Chat"],
        summary="List all chat sessions",
        parameters=[
            OpenApiParameter("search", OpenApiTypes.STR, description="Search by title"),
            OpenApiParameter("is_active", OpenApiTypes.BOOL, description="Filter by active status"),
            OpenApiParameter("page", OpenApiTypes.INT, description="Page number"),
            OpenApiParameter("page_size", OpenApiTypes.INT, description="Items per page"),
        ]
    )
    def get(self, request):
        qs = ChatSession.objects.filter(user=request.user)
        search = request.query_params.get("search")
        is_active = request.query_params.get("is_active")
        if search:
            qs = qs.filter(title__icontains=search)
        if is_active is not None:
            qs = qs.filter(is_active=is_active.lower() == "true")
        paginator = StandardPagination()
        page = paginator.paginate_queryset(qs, request)
        return paginator.get_paginated_response(ChatSessionSerializer(page, many=True).data)

    @extend_schema(tags=["Chat"], summary="Create new chat session", request=ChatSessionSerializer, responses={201: ChatSessionSerializer})
    def post(self, request):
        title = request.data.get("title", "New Chat")
        session = ChatSession.objects.create(user=request.user, title=title)
        return APIResponse.created(ChatSessionSerializer(session).data)


class ChatSessionDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["Chat"], summary="Get chat session with messages")
    def get(self, request, pk):
        session = get_object_or_404(ChatSession, pk=pk, user=request.user)
        return APIResponse.success(ChatSessionDetailSerializer(session).data)

    @extend_schema(tags=["Chat"], summary="Delete chat session")
    def delete(self, request, pk):
        session = get_object_or_404(ChatSession, pk=pk, user=request.user)
        session.delete()
        return APIResponse.success(message="Session deleted")


class SendMessageView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["Chat"], summary="Send message and get AI response", request=SendMessageSerializer, responses={200: ChatMessageSerializer})
    def post(self, request):
        serializer = SendMessageSerializer(data=request.data)
        if not serializer.is_valid():
            return APIResponse.error("Validation error", serializer.errors)

        data = serializer.validated_data
        session_id = data.get("session_id")

        if session_id:
            session = get_object_or_404(ChatSession, pk=session_id, user=request.user)
        else:
            session = ChatSession.objects.create(user=request.user, title=data["message"][:50])

        ChatMessage.objects.create(session=session, role=ChatMessage.Role.USER, content=data["message"])

        from services.ai.router import ai_router
        from services.ai.prompts import CHAT_SYSTEM
        response = async_to_sync(ai_router.complete)(data["message"], CHAT_SYSTEM)

        assistant_msg = ChatMessage.objects.create(
            session=session,
            role=ChatMessage.Role.ASSISTANT,
            content=response.content,
            ai_provider=response.provider,
        )

        return APIResponse.success({
            "session_id": str(session.id),
            "message": ChatMessageSerializer(assistant_msg).data,
        })
