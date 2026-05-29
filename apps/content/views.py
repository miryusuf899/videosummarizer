from rest_framework import permissions
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes
from django.shortcuts import get_object_or_404

from .models import ContentLink
from .serializers import ContentLinkSerializer, ContentLinkCreateSerializer
from utils.response import APIResponse
from utils.pagination import StandardPagination


def detect_source(url):
    if "youtube.com" in url or "youtu.be" in url:
        return "youtube"
    elif "tiktok.com" in url:
        return "tiktok"
    return "instagram"


class ContentLinkCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["Content"], summary="Submit YouTube, TikTok or Instagram URL", request=ContentLinkCreateSerializer, responses={201: ContentLinkSerializer})
    def post(self, request):
        serializer = ContentLinkCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return APIResponse.error("Validation error", serializer.errors)
        url = serializer.validated_data["url"]
        content = ContentLink.objects.create(user=request.user, url=url, source_type=detect_source(url))
        from apps.summarizer.tasks import process_content_link
        process_content_link.delay(str(content.id))
        return APIResponse.created(ContentLinkSerializer(content).data, "URL submitted. Processing started.")


class ContentLinkListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        tags=["Content"],
        summary="List all submitted URLs",
        parameters=[
            OpenApiParameter("source_type", OpenApiTypes.STR, description="Filter: youtube, tiktok, instagram"),
            OpenApiParameter("status", OpenApiTypes.STR, description="Filter: pending, processing, done, failed"),
            OpenApiParameter("search", OpenApiTypes.STR, description="Search in title or URL"),
            OpenApiParameter("page", OpenApiTypes.INT, description="Page number"),
            OpenApiParameter("page_size", OpenApiTypes.INT, description="Items per page"),
        ]
    )
    def get(self, request):
        qs = ContentLink.objects.filter(user=request.user)
        source_type = request.query_params.get("source_type")
        status = request.query_params.get("status")
        search = request.query_params.get("search")
        if source_type:
            qs = qs.filter(source_type=source_type)
        if status:
            qs = qs.filter(status=status)
        if search:
            qs = qs.filter(title__icontains=search) | qs.filter(url__icontains=search)
        paginator = StandardPagination()
        page = paginator.paginate_queryset(qs, request)
        return paginator.get_paginated_response(ContentLinkSerializer(page, many=True).data)


class ContentLinkDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["Content"], summary="Get content link details")
    def get(self, request, pk):
        link = get_object_or_404(ContentLink, pk=pk, user=request.user)
        return APIResponse.success(ContentLinkSerializer(link).data)

    @extend_schema(tags=["Content"], summary="Delete content link")
    def delete(self, request, pk):
        link = get_object_or_404(ContentLink, pk=pk, user=request.user)
        link.delete()
        return APIResponse.success(message="Deleted successfully")


class ContentStatusView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["Content"], summary="Get content processing status")
    def get(self, request, pk):
        link = get_object_or_404(ContentLink, pk=pk, user=request.user)
        return APIResponse.success({
            "id": str(link.id),
            "status": link.status,
            "title": link.title,
            "error_message": link.error_message,
        })
