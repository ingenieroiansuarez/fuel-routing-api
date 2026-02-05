import json
import logging
from typing import Any, Dict
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.db import IntegrityError

from .models import RouteCache, FuelStation
from .serializers import RouteRequestSerializer
from .services import ORSClient, FuelOptimizer
from .geocoding import GeocodingService

logger = logging.getLogger(__name__)


class RouteView(APIView):
    
    def post(self, request):
        serializer = RouteRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )
        
        origin: str = serializer.validated_data['origin'].strip()  # type: ignore
        destination: str = serializer.validated_data['destination'].strip()  # type: ignore
        
        logger.info(f"Route request: {origin} -> {destination}")
        
        cached = RouteCache.objects.filter(
            origin=origin,
            destination=destination
        ).first()
        
        if cached:
            logger.info("Using cached route")
            route_data = {
                'distance_miles': float(cached.distance_miles),
                'geometry': json.loads(cached.route_geometry)
            }
        else:
            geocoding_service = GeocodingService()
            origin_coords = geocoding_service.geocode(origin)
            dest_coords = geocoding_service.geocode(destination)
            
            if not origin_coords or not dest_coords:
                return Response(
                    {
                        'error': 'Could not geocode locations. Please check spelling and format.'
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            ors_client = ORSClient()
            
            try:
                route_data = ors_client.get_route(origin_coords, dest_coords)
            except ValueError as e:
                logger.error(f"ORS error: {e}")
                return Response(
                    {'error': str(e)},
                    status=status.HTTP_503_SERVICE_UNAVAILABLE
                )
            
            try:
                RouteCache.objects.create(
                    origin=origin,
                    destination=destination,
                    distance_miles=route_data['distance_miles'],
                    route_geometry=json.dumps(route_data['geometry'])
                )
                logger.info("Route cached successfully")
            except IntegrityError:
                logger.info("Route already cached by concurrent request")
        
        stations = FuelStation.objects.all()
        
        if not stations.exists():
            return Response(
                {'error': 'No fuel stations loaded. Please run: python manage.py load_fuel_prices'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        optimizer = FuelOptimizer()
        stops = optimizer.calculate_stops(route_data['geometry'], stations)
        
        total_cost = sum(stop['cost'] for stop in stops)
        total_gallons = float(route_data['distance_miles']) / FuelOptimizer.MPG
        
        response_data = {
            'origin': origin,
            'destination': destination,
            'distance_miles': float(route_data['distance_miles']),
            'route_geometry': route_data['geometry'],
            'fuel_plan': {
                'total_gallons': round(total_gallons, 2),
                'total_cost_usd': round(total_cost, 2),
                'stops': [
                    {
                        'order': s['order'],
                        'at_mile': round(s['at_mile'], 1),
                        'station_name': s['station'].name,
                        'city': s['station'].city,
                        'state': s['station'].state,
                        'price_per_gallon': float(s['station'].retail_price),
                        'gallons': s['gallons'],
                        'cost': round(s['cost'], 2)
                    }
                    for s in stops
                ]
            }
        }
        
        logger.info(
            f"Route calculated: {route_data['distance_miles']} mi, "
            f"{len(stops)} stops, ${total_cost:.2f} total"
        )
        
        return Response(response_data, status=status.HTTP_200_OK)
