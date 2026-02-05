import requests
import logging
import time

logger = logging.getLogger(__name__)


class GeocodingService:
    BASE_URL = "https://nominatim.openstreetmap.org/search"
    
    def __init__(self):
        self.last_request_time = 0
        
    def geocode(self, location):
        time_since_last = time.time() - self.last_request_time
        if time_since_last < 1.1:
            time.sleep(1.1 - time_since_last)
        
        params = {
            'q': location,
            'format': 'json',
            'limit': 1,
            'countrycodes': 'us'
        }
        
        headers = {
            'User-Agent': 'FuelRoutingAPI/1.0'
        }
        
        try:
            logger.info(f"Geocoding: {location}")
            response = requests.get(
                self.BASE_URL,
                params=params,
                headers=headers,
                timeout=5
            )
            response.raise_for_status()
            
            self.last_request_time = time.time()
            
            data = response.json()
            
            if data and len(data) > 0:
                result = data[0]
                lon = float(result['lon'])
                lat = float(result['lat'])
                logger.info(f"Geocoded {location} -> [{lon}, {lat}]")
                return [lon, lat]
            else:
                logger.warning(f"No geocoding results for: {location}")
                return None
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Geocoding API error: {e}")
            return None
