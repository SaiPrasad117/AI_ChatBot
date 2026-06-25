# Django admin
from django.contrib import admin

# URL routing
from django.urls import path, include


urlpatterns = [
    # Admin panel
    path("admin/", admin.site.urls),

    # Load chatbotapp urls at root
    path("", include("chatbotapp.urls")),
]