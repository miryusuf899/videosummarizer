from django.urls import path
from . import views

urlpatterns = [
    path("", views.SummaryListView.as_view(), name="summary_list"),
    path("create/", views.SummaryCreateView.as_view(), name="summary_create"),
    path("<uuid:pk>/", views.SummaryDetailView.as_view(), name="summary_detail"),
    path("<uuid:pk>/status/", views.SummaryStatusView.as_view(), name="summary_status"),
]
