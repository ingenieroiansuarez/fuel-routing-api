"""
Tests for routing API.
"""
from decimal import Decimal
from django.test import TestCase
from rest_framework.test import APIClient
from unittest.mock import patch, MagicMock
from routing_api.models import FuelStation, RouteCache
from routing_api.utils import haversine_miles
from routing_api.services import FuelOptimizer


class HaversineTests(TestCase):
    """Test distance calculations"""
    
    def test_haversine_seattle_to_portland(self):
        """Test distance between Seattle and Portland (~145 miles actual)"""
        seattle_lat, seattle_lon = 47.6062, -122.3321
        portland_lat, portland_lon = 45.5231, -122.6765
        
        distance = haversine_miles(seattle_lat, seattle_lon, portland_lat, portland_lon)
        
        # Actual distance is ~145 miles
        self.assertAlmostEqual(distance, 145, delta=15)
    
    def test_haversine_same_point(self):
        """Distance from point to itself should be 0"""
        distance = haversine_miles(40.0, -120.0, 40.0, -120.0)
        self.assertAlmostEqual(distance, 0, places=1)


class FuelStationModelTests(TestCase):
    """Test FuelStation model"""
    
    def setUp(self):
        self.station = FuelStation.objects.create(
            opis_id='TEST001',
            name='Test Station',
            address='123 Test St',
            city='Test City',
            state='CA',
            retail_price=Decimal('3.50'),
            latitude=Decimal('34.05'),
            longitude=Decimal('-118.24')
        )
    
    def test_station_creation(self):
        """Test station is created correctly"""
        self.assertEqual(self.station.name, 'Test Station')
        self.assertEqual(self.station.state, 'CA')
        self.assertEqual(self.station.retail_price, Decimal('3.50'))
    
    def test_station_str(self):
        """Test string representation"""
        expected = "Test Station - Test City, CA"
        self.assertEqual(str(self.station), expected)


class RouteCacheModelTests(TestCase):
    """Test RouteCache model"""
    
    def test_cache_creation(self):
        """Test route cache is created"""
        cache = RouteCache.objects.create(
            origin='Seattle, WA',
            destination='Portland, OR',
            distance_miles=Decimal('173.5'),
            route_geometry='{"type":"LineString","coordinates":[[]]}'
        )
        
        self.assertEqual(cache.origin, 'Seattle, WA')
        self.assertEqual(cache.distance_miles, Decimal('173.5'))
    
    def test_unique_constraint(self):
        """Test that same origin-destination can't be cached twice"""
        RouteCache.objects.create(
            origin='Seattle, WA',
            destination='Portland, OR',
            distance_miles=Decimal('173.5'),
            route_geometry='{}'
        )
        
        # Try to create duplicate
        with self.assertRaises(Exception):
            RouteCache.objects.create(
                origin='Seattle, WA',
                destination='Portland, OR',
                distance_miles=Decimal('173.5'),
                route_geometry='{}'
            )


class RouteAPITests(TestCase):
    """Test route API endpoint"""
    
    def setUp(self):
        self.client = APIClient()
        
        # Create sample stations
        FuelStation.objects.create(
            opis_id='TS001',
            name='Test Station 1',
            address='Address 1',
            city='Redding',
            state='CA',
            retail_price=Decimal('3.50'),
            latitude=Decimal('40.5865'),
            longitude=Decimal('-122.3917')
        )
        FuelStation.objects.create(
            opis_id='TS002',
            name='Test Station 2',
            address='Address 2',
            city='Bakersfield',
            state='CA',
            retail_price=Decimal('3.75'),
            latitude=Decimal('35.3733'),
            longitude=Decimal('-119.0187')
        )
    
    def test_missing_fields(self):
        """Test validation for missing fields"""
        response = self.client.post('/api/route/', {}, format='json')
        self.assertEqual(response.status_code, 400)
    
    def test_same_origin_destination(self):
        """Test validation for same origin and destination"""
        response = self.client.post('/api/route/', {
            'origin': 'Seattle, WA',
            'destination': 'Seattle, WA'
        }, format='json')
        self.assertEqual(response.status_code, 400)
    
    @patch('routing_api.views.ORSClient.get_route')
    def test_successful_route(self, mock_get_route):
        """Test successful route calculation"""
        # Mock ORS response
        mock_get_route.return_value = {
            'distance_miles': Decimal('1135.2'),
            'geometry': {
                'type': 'LineString',
                'coordinates': [
                    [-122.3321, 47.6062],  # Seattle
                    [-122.3917, 40.5865],  # Redding
                    [-119.0187, 35.3733],  # Bakersfield
                    [-118.2437, 34.0522]   # LA
                ]
            }
        }
        
        response = self.client.post('/api/route/', {
            'origin': 'Seattle, WA',
            'destination': 'Los Angeles, CA'
        }, format='json')
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        
        # Check response structure
        self.assertIn('origin', data)
        self.assertIn('destination', data)
        self.assertIn('distance_miles', data)
        self.assertIn('route_geometry', data)
        self.assertIn('fuel_plan', data)
        
        # Check fuel plan
        fuel_plan = data['fuel_plan']
        self.assertIn('total_gallons', fuel_plan)
        self.assertIn('total_cost_usd', fuel_plan)
        self.assertIn('stops', fuel_plan)
    
    @patch('routing_api.views.ORSClient.get_route')
    def test_route_caching(self, mock_get_route):
        """Test that routes are cached"""
        mock_get_route.return_value = {
            'distance_miles': Decimal('173.5'),
            'geometry': {
                'type': 'LineString',
                'coordinates': [[-122.3321, 47.6062], [-122.6765, 45.5231]]
            }
        }
        
        # First request - should call ORS
        response1 = self.client.post('/api/route/', {
            'origin': 'Seattle, WA',
            'destination': 'Portland, OR'
        }, format='json')
        self.assertEqual(response1.status_code, 200)
        self.assertEqual(mock_get_route.call_count, 1)
        
        # Second request - should use cache
        response2 = self.client.post('/api/route/', {
            'origin': 'Seattle, WA',
            'destination': 'Portland, OR'
        }, format='json')
        self.assertEqual(response2.status_code, 200)
        self.assertEqual(mock_get_route.call_count, 1)  # Not called again
        
        # Verify cache was created
        cache_exists = RouteCache.objects.filter(
            origin='Seattle, WA',
            destination='Portland, OR'
        ).exists()
        self.assertTrue(cache_exists)


class FuelOptimizerTests(TestCase):
    """Test fuel optimization logic"""
    
    def setUp(self):
        self.optimizer = FuelOptimizer()
        
        # Create test stations
        self.stations = [
            FuelStation.objects.create(
                opis_id=f'TS{i}',
                name=f'Station {i}',
                address=f'Address {i}',
                city='Test City',
                state='CA',
                retail_price=Decimal('3.50'),
                latitude=Decimal('35.0') + Decimal(i),
                longitude=Decimal('-120.0')
            )
            for i in range(5)
        ]
    
    def test_estimate_distance(self):
        """Test distance estimation from coordinates"""
        coords = [
            [-122.3321, 47.6062],  # Seattle
            [-122.6765, 45.5231]   # Portland
        ]
        
        distance = self.optimizer._estimate_distance(coords)
        
        # Should be approximately 145 miles
        self.assertGreater(distance, 130)
        self.assertLess(distance, 160)
    
    def test_interpolate_point(self):
        """Test point interpolation along route"""
        coords = [
            [-120.0, 30.0],
            [-120.0, 40.0]
        ]
        total_distance = 690  # ~10 degrees latitude
        
        # Point at 50% should be around midpoint
        lat, lon = self.optimizer._interpolate_point(coords, 345, total_distance)
        
        self.assertAlmostEqual(lat, 35.0, delta=5)
        self.assertEqual(lon, -120.0)
