import requests
import logging
from decimal import Decimal
from django.conf import settings
from .utils import haversine_miles

logger = logging.getLogger(__name__)

class ORSClient:
    BASE_URL = "https://graphhopper.com/api/1/route"
    
    def get_route(self, origin_coords, dest_coords):
        url = f"{self.BASE_URL}?key={settings.ORS_API_KEY}&points_encoded=false&vehicle=car"
        
        headers = {
            'Content-Type': 'application/json'
        }
        
        body = {
            'points': [origin_coords, dest_coords]
        }
        
        try:
            logger.info(f"Calling ORS API: {origin_coords} -> {dest_coords}")
            response = requests.post(
                url,
                json=body,
                headers=headers,
                timeout=10
            )
            response.raise_for_status()
            data = response.json()
            
            logger.info(f"GraphHopper API Response keys: {data.keys()}")
            
            if 'message' in data:
                logger.error(f"GraphHopper API error: {data['message']}")
                raise ValueError(f"Route service error: {data['message']}")
            
            if 'paths' not in data or not data['paths']:
                logger.error(f"Invalid GraphHopper response: {data}")
                raise ValueError("Route service returned invalid response")
                
            path = data['paths'][0]
            distance_meters = path['distance']
            
            geometry = path['points']
            
            if not isinstance(geometry, dict):
                logger.error(f"Unexpected geometry format: {type(geometry)}")
                geometry = {
                    'type': 'LineString',
                    'coordinates': [origin_coords, dest_coords]
                }
            
            distance_miles = Decimal(distance_meters) * Decimal('0.000621371')
            
            logger.info(f"Route calculated: {distance_miles} miles")
            
            return {
                'distance_miles': distance_miles,
                'geometry': geometry
            }
            
        except requests.exceptions.Timeout:
            logger.error("GraphHopper API timeout")
            raise ValueError("Route service timeout. Please try again.")
            
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 429:
                logger.error("GraphHopper API rate limit exceeded")
                raise ValueError("Route service temporarily unavailable (rate limit)")
            elif e.response.status_code in [401, 403]:
                error_msg = e.response.text
                logger.error(f"GraphHopper API auth error ({e.response.status_code}): {error_msg}. Using fallback.")
                return self._calculate_direct_route(origin_coords, dest_coords)
            logger.error(f"GraphHopper API HTTP error: {e} - Response: {e.response.text}")
            raise ValueError(f"Route service error: {e.response.status_code}")
            
        except Exception as e:
            logger.error(f"GraphHopper API unexpected error: {e}. Using fallback calculation.")
            return self._calculate_direct_route(origin_coords, dest_coords)
    
    def _calculate_direct_route(self, origin_coords, dest_coords):
        from .utils import haversine_miles
        
        distance_miles = Decimal(str(haversine_miles(
            origin_coords[1], origin_coords[0],
            dest_coords[1], dest_coords[0]
        )))
        
        distance_miles = distance_miles * Decimal('1.15')
        
        geometry = {
            'type': 'LineString',
            'coordinates': [origin_coords, dest_coords]
        }
        
        logger.warning(f"Using fallback direct route: {distance_miles} miles")
        
        return {
            'distance_miles': distance_miles,
            'geometry': geometry
        }

class FuelOptimizer:
    MPG = 10
    TANK_SIZE = 50
    RANGE = 500
    SEARCH_RADIUS = 30
    
    def calculate_stops(self, route_geometry, stations):
        coordinates = route_geometry['coordinates']
        
        total_distance = self._estimate_distance(coordinates)
        
        logger.info(f"Calculating fuel stops for {total_distance:.1f} mile route")
        
        stops_needed = int(total_distance / self.RANGE)
        if (total_distance % self.RANGE) > 50:
            stops_needed += 1
        
        logger.info(f"Need {stops_needed} fuel stops")
        
        stops = []
        for i in range(1, stops_needed + 1):
            target_mile = min(i * self.RANGE, total_distance)
            
            point = self._interpolate_point(coordinates, target_mile, total_distance)
            
            station = self._find_cheapest_station(point, stations)
            
            if station:
                stops.append({
                    'order': i,
                    'at_mile': float(target_mile),
                    'station': station,
                    'gallons': self.TANK_SIZE,
                    'cost': float(station.retail_price * self.TANK_SIZE)
                })
                logger.info(
                    f"Stop {i} at mile {target_mile:.0f}: "
                    f"{station.name} (${station.retail_price}/gal)"
                )
            else:
                logger.warning(f"No station found for stop {i} at mile {target_mile}")
        
        return stops
    
    def _estimate_distance(self, coords):
        total = 0
        for i in range(len(coords) - 1):
            lon1, lat1 = coords[i]
            lon2, lat2 = coords[i + 1]
            total += haversine_miles(lat1, lon1, lat2, lon2)
        return total
    
    def _interpolate_point(self, coords, target_mile, total_distance):
        if target_mile >= total_distance:
            lon, lat = coords[-1]
            return (lat, lon)
        
        ratio = target_mile / total_distance
        idx = int(ratio * (len(coords) - 1))
        idx = min(idx, len(coords) - 1)
        
        lon, lat = coords[idx]
        return (lat, lon)
    
    def _find_cheapest_station(self, point, stations):
        lat, lon = point
        
        delta = self.SEARCH_RADIUS / 69.0
        
        nearby = stations.filter(
            latitude__range=(Decimal(lat - delta), Decimal(lat + delta)),
            longitude__range=(Decimal(lon - delta), Decimal(lon + delta))
        )
        
        candidates = []
        for station in nearby:
            dist = haversine_miles(
                lat, lon,
                float(station.latitude),
                float(station.longitude)
            )
            if dist <= self.SEARCH_RADIUS:
                candidates.append(station)
        
        if not candidates:
            logger.warning(f"No stations in {self.SEARCH_RADIUS}mi radius, expanding search")
            delta_expanded = (self.SEARCH_RADIUS * 3) / 69.0
            nearby_expanded = stations.filter(
                latitude__range=(Decimal(lat - delta_expanded), Decimal(lat + delta_expanded)),
                longitude__range=(Decimal(lon - delta_expanded), Decimal(lon + delta_expanded))
            )[:10]
            
            if nearby_expanded:
                return min(nearby_expanded, key=lambda s: s.retail_price)
            return None
        
        return min(candidates, key=lambda s: s.retail_price)
