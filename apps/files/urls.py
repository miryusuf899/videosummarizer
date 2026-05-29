from django.urls import path
from . import views

urlpatterns = [
    path("upload/", views.FileUploadView.as_view(), name="file_upload"),
    path("", views.FileListView.as_view(), name="file_list"),
    path("<uuid:pk>/", views.FileDetailView.as_view(), name="file_detail"),
]
