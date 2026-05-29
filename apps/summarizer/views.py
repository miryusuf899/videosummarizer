from rest_framework import permissions
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes
from django.shortcuts import get_object_or_404

from .models import Summary
from .serializers import SummarySerializer, SummaryCreateSerializer
from utils.response import APIResponse
from utils.pagination import StandardPagination


class SummaryCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["Summarizer"], summary="Create a new summary", request=SummaryCreateSerializer, responses={201: SummarySerializer})
    def post(self, request):
        serializer = SummaryCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return APIResponse.error("Validation error", serializer.errors)
        data = serializer.validated_data
        summary = Summary.objects.create(
            user=request.user,
            summary_type=data.get("summary_type", "short"),
            output_language=data.get("output_language", "en"),
            content_link_id=data.get("content_link_id"),
            uploaded_file_id=data.get("uploaded_file_id"),
        )
        from apps.summarizer.tasks import process_summary
        process_summary.delay(str(summary.id))
        return APIResponse.created(SummarySerializer(summary).data, "Summary creation started")


class SummaryListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        tags=["Summarizer"],
        summary="List all summaries",
        parameters=[
            OpenApiParameter("status", OpenApiTypes.STR, description="Filter: pending, processing, done, failed"),
            OpenApiParameter("summary_type", OpenApiTypes.STR, description="Filter: short, detailed, bullets, insights, timeline"),
            OpenApiParameter("search", OpenApiTypes.STR, description="Search in summary text"),
            OpenApiParameter("page", OpenApiTypes.INT, description="Page number"),
            OpenApiParameter("page_size", OpenApiTypes.INT, description="Items per page (max 100)"),
        ]
    )
    def get(self, request):
        qs = Summary.objects.filter(user=request.user)
        status = request.query_params.get("status")
        summary_type = request.query_params.get("summary_type")
        search = request.query_params.get("search")
        if status:
            qs = qs.filter(status=status)
        if summary_type:
            qs = qs.filter(summary_type=summary_type)
        if search:
            qs = qs.filter(short_summary__icontains=search)
        paginator = StandardPagination()
        page = paginator.paginate_queryset(qs, request)
        return paginator.get_paginated_response(SummarySerializer(page, many=True).data)


class SummaryDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["Summarizer"], summary="Get summary details")
    def get(self, request, pk):
        summary = get_object_or_404(Summary, pk=pk, user=request.user)
        return APIResponse.success(SummarySerializer(summary).data)

    @extend_schema(tags=["Summarizer"], summary="Delete summary")
    def delete(self, request, pk):
        summary = get_object_or_404(Summary, pk=pk, user=request.user)
        summary.delete()
        return APIResponse.success(message="Deleted successfully")


class SummaryStatusView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["Summarizer"], summary="Get summary processing status")
    def get(self, request, pk):
        summary = get_object_or_404(Summary, pk=pk, user=request.user)
        return APIResponse.success({
            "id": str(summary.id),
            "status": summary.status,
            "ai_provider_used": summary.ai_provider_used,
            "error_message": summary.error_message,
        })
