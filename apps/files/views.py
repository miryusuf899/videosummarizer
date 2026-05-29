from rest_framework import permissions
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes
from django.shortcuts import get_object_or_404

from .models import UploadedFile
from .serializers import UploadedFileSerializer, FileUploadSerializer
from utils.response import APIResponse
from utils.pagination import StandardPagination


def get_file_type(mime_type):
    mapping = {
        "video/mp4": "video",
        "image/jpeg": "image",
        "image/png": "image",
        "image/webp": "image",
        "application/pdf": "pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "xlsx",
        "text/plain": "txt",
    }
    return mapping.get(mime_type, "txt")


class FileUploadView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(tags=["Files"], summary="Upload a file", request=FileUploadSerializer, responses={201: UploadedFileSerializer})
    def post(self, request):
        serializer = FileUploadSerializer(data=request.data)
        if not serializer.is_valid():
            return APIResponse.error("Validation error", serializer.errors)
        file = serializer.validated_data["file"]
        mime_type = file.content_type or "text/plain"
        uploaded = UploadedFile.objects.create(
            user=request.user,
            file=file,
            original_name=file.name,
            file_type=get_file_type(mime_type),
            mime_type=mime_type,
            size=file.size,
        )
        from apps.summarizer.tasks import process_uploaded_file
        process_uploaded_file.delay(str(uploaded.id))
        return APIResponse.created(UploadedFileSerializer(uploaded).data, "File uploaded. Processing started.")


class FileListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        tags=["Files"],
        summary="List all uploaded files",
        parameters=[
            OpenApiParameter("file_type", OpenApiTypes.STR, description="Filter: video, image, pdf, docx, xlsx, txt"),
            OpenApiParameter("status", OpenApiTypes.STR, description="Filter: pending, processing, done, failed"),
            OpenApiParameter("search", OpenApiTypes.STR, description="Search by filename"),
            OpenApiParameter("page", OpenApiTypes.INT, description="Page number"),
            OpenApiParameter("page_size", OpenApiTypes.INT, description="Items per page"),
        ]
    )
    def get(self, request):
        qs = UploadedFile.objects.filter(user=request.user)
        file_type = request.query_params.get("file_type")
        status = request.query_params.get("status")
        search = request.query_params.get("search")
        if file_type:
            qs = qs.filter(file_type=file_type)
        if status:
            qs = qs.filter(status=status)
        if search:
            qs = qs.filter(original_name__icontains=search)
        paginator = StandardPagination()
        page = paginator.paginate_queryset(qs, request)
        return paginator.get_paginated_response(UploadedFileSerializer(page, many=True).data)


class FileDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["Files"], summary="Get file details")
    def get(self, request, pk):
        file = get_object_or_404(UploadedFile, pk=pk, user=request.user)
        return APIResponse.success(UploadedFileSerializer(file).data)

    @extend_schema(tags=["Files"], summary="Delete a file")
    def delete(self, request, pk):
        file = get_object_or_404(UploadedFile, pk=pk, user=request.user)
        file.file.delete()
        file.delete()
        return APIResponse.success(message="File deleted successfully")
