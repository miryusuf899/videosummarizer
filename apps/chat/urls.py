from django.urls import path
from . import views

urlpatterns = [
    path("sessions/", views.ChatSessionListView.as_view(), name="chat_sessions"),
    path("sessions/<uuid:pk>/", views.ChatSessionDetailView.as_view(), name="chat_session_detail"),
    path("send/", views.SendMessageView.as_view(), name="send_message"),
]
