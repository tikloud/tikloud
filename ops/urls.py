from django.urls import path

from .views import health, readyz

app_name = "ops"

urlpatterns = [
    path("health", health, name="health"),
    path("readyz", readyz, name="readyz"),
]
