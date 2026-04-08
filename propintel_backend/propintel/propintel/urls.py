from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path("admin/", admin.site.urls),

    # All API traffic flows through a single versioned prefix.
    # The internal routing from here is handled by the dispatcher.
    path("api/v1/", include("api.urls")),

    # JWT token endpoints (obtain + refresh)
    path("api/v1/auth/", include("modules.auth.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
