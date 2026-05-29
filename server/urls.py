# server/urls.py
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView,
)

urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),

    # API v1
    path('api/v1/auth/', include('apps.accounts.urls')),
    path('api/v1/content/', include('apps.content.urls')),
    path('api/v1/files/', include('apps.files.urls')),
    path('api/v1/summarizer/', include('apps.summarizer.urls')),
    path('api/v1/chat/', include('apps.chat.urls')),
    path('api/v1/ai/', include('apps.ai.urls')),

    # Swagger
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url='/api/schema/'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url='/api/schema/'), name='redoc'),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)