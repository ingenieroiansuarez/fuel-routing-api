"""
Management command to seed demo routes for presentation.
Bypasses ORS API and creates pre-calculated routes in cache.
"""
from django.core.management.base import BaseCommand
from routing_api.models import RouteCache
from decimal import Decimal


class Command(BaseCommand):
    help = 'Seeds demo routes with pre-calculated data'

    def handle(self, *args, **options):
        # Clear existing cache
        RouteCache.objects.all().delete()
        
        routes = [
            {
                'origin': 'Seattle, WA',
                'destination': 'Los Angeles, CA',
                'distance_miles': Decimal('1135.2'),
                'route_geometry': {
                    "type": "LineString",
                    "coordinates": [
                        [-122.3321, 47.6062],   # Seattle
                        [-122.4, 46.5],
                        [-123.0, 44.0],         # Near Portland
                        [-123.5, 42.0],
                        [-122.0, 40.5],
                        [-121.5, 38.5],         # Sacramento area
                        [-120.5, 36.5],
                        [-119.0, 35.5],
                        [-118.5, 34.5],
                        [-118.2437, 34.0522]    # Los Angeles
                    ]
                }
            },
            {
                'origin': 'Seattle, WA',
                'destination': 'San Francisco, CA',
                'distance_miles': Decimal('807.8'),
                'route_geometry': {
                    "type": "LineString",
                    "coordinates": [
                        [-122.3321, 47.6062],   # Seattle
                        [-122.5, 46.0],
                        [-123.0, 44.5],
                        [-123.5, 42.5],
                        [-122.5, 40.0],
                        [-122.4194, 37.7749]    # San Francisco
                    ]
                }
            },
            {
                'origin': 'Los Angeles, CA',
                'destination': 'Phoenix, AZ',
                'distance_miles': Decimal('372.9'),
                'route_geometry': {
                    "type": "LineString",
                    "coordinates": [
                        [-118.2437, 34.0522],   # Los Angeles
                        [-117.5, 33.8],
                        [-116.0, 33.5],
                        [-115.0, 33.3],
                        [-114.0, 33.2],
                        [-112.0740, 33.4484]    # Phoenix
                    ]
                }
            },
            {
                'origin': 'San Francisco, CA',
                'destination': 'Los Angeles, CA',
                'distance_miles': Decimal('382.1'),
                'route_geometry': {
                    "type": "LineString",
                    "coordinates": [
                        [-122.4194, 37.7749],   # San Francisco
                        [-121.5, 36.5],
                        [-120.5, 35.5],
                        [-119.5, 35.0],
                        [-118.5, 34.5],
                        [-118.2437, 34.0522]    # Los Angeles
                    ]
                }
            },
            {
                'origin': 'Phoenix, AZ',
                'destination': 'Los Angeles, CA',
                'distance_miles': Decimal('372.9'),
                'route_geometry': {
                    "type": "LineString",
                    "coordinates": [
                        [-112.0740, 33.4484],   # Phoenix
                        [-114.0, 33.2],
                        [-115.0, 33.3],
                        [-116.0, 33.5],
                        [-117.5, 33.8],
                        [-118.2437, 34.0522]    # Los Angeles
                    ]
                }
            }
        ]
        
        created = 0
        for route_data in routes:
            RouteCache.objects.create(**route_data)
            created += 1
            self.stdout.write(
                self.style.SUCCESS(
                    f"✓ {route_data['origin']} → {route_data['destination']} ({route_data['distance_miles']} mi)"
                )
            )
        
        self.stdout.write(
            self.style.SUCCESS(f'\n🎉 Successfully seeded {created} demo routes!')
        )
        self.stdout.write('💡 These routes will work without ORS API calls')
