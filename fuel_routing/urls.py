"""
URL configuration for fuel_routing project.
"""
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('routing_api.urls')),
]
