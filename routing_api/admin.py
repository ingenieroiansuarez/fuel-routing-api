from django.contrib import admin
from .models import FuelStation, RouteCache


@admin.register(FuelStation)
class FuelStationAdmin(admin.ModelAdmin):
    list_display = ['name', 'city', 'state', 'retail_price', 'latitude', 'longitude']
    list_filter = ['state']
    search_fields = ['name', 'city', 'state']


@admin.register(RouteCache)
class RouteCacheAdmin(admin.ModelAdmin):
    list_display = ['origin', 'destination', 'distance_miles', 'created_at']
    list_filter = ['created_at']
    search_fields = ['origin', 'destination']
    readonly_fields = ['created_at']
