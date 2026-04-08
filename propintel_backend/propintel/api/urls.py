"""
api/urls.py
"""
from django.urls import path
from api.views import ProcessView, HealthView, RegistryView

urlpatterns = [
    path("process/", ProcessView.as_view(), name="process"),
    path("health/", HealthView.as_view(), name="health"),
    path("registry/", RegistryView.as_view(), name="registry"),
]
