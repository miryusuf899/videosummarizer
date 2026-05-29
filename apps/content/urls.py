from django.urls import path
from . import views

urlpatterns = [
    path("", views.ContentLinkListView.as_view(), name="content_list"),
    path("submit/", views.ContentLinkCreateView.as_view(), name="content_submit"),
    path("<uuid:pk>/", views.ContentLinkDetailView.as_view(), name="content_detail"),
    path("<uuid:pk>/status/", views.ContentStatusView.as_view(), name="content_status"),
]
