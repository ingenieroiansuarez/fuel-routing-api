"""
Management command to load fuel prices from CSV file.

Usage:
    python manage.py load_fuel_prices data/fuel_prices.csv
"""
import csv
from decimal import Decimal
from django.core.management.base import BaseCommand, CommandError
from routing_api.models import FuelStation


class Command(BaseCommand):
    help = 'Load fuel station prices from CSV file'
    
    def add_arguments(self, parser):
        parser.add_argument(
            'csv_file',
            type=str,
            help='Path to CSV file with fuel prices'
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing stations before loading'
        )
    
    def handle(self, *args, **options):
        csv_file = options['csv_file']
        clear = options['clear']
        
        if clear:
            count = FuelStation.objects.count()
            FuelStation.objects.all().delete()
            self.stdout.write(
                self.style.WARNING(f'Deleted {count} existing stations')
            )
        
        try:
            with open(csv_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                
                stations = []
                skipped = 0
                
                for row in reader:
                    try:
                        # Extract and clean data
                        opis_id = row.get('OPIS Truckstop ID', '').strip()
                        name = row.get('Truckstop Name', '').strip()
                        address = row.get('Address', '').strip()
                        city = row.get('City', '').strip()
                        state = row.get('State', '').strip()
                        price_str = row.get('Retail Price', '').strip()
                        
                        # Validate required fields
                        if not all([opis_id, name, city, state, price_str]):
                            skipped += 1
                            continue
                        
                        # Parse price
                        try:
                            price = Decimal(price_str.replace('$', ''))
                        except:
                            skipped += 1
                            continue
                        
                        # Get lat/lon (if provided in CSV, otherwise use state center)
                        lat_str = row.get('Latitude', '').strip()
                        lon_str = row.get('Longitude', '').strip()
                        
                        # State center coordinates (for demo without geocoding)
                        STATE_CENTERS = {
                            'CA': (36.7783, -119.4179),
                            'AZ': (34.0489, -111.0937),
                            'OR': (43.8041, -120.5542),
                            'WA': (47.7511, -120.7401),
                            'NV': (38.8026, -116.4194),
                            'TX': (31.9686, -99.9018),
                            'OK': (35.0078, -97.0929),
                            'WI': (43.7844, -88.7879),
                            'NJ': (40.0583, -74.4057),
                            'VA': (37.4316, -78.6569),
                            'AL': (32.3182, -86.9023),
                            'IN': (40.2672, -86.1349),
                            'IA': (41.8780, -93.0977),
                            'ND': (47.5515, -101.0020),
                            'CO': (39.5501, -105.7821),
                            'DE': (38.9108, -75.5277),
                            'FL': (27.6648, -81.5158),
                            'GA': (32.1656, -82.9001),
                            'MI': (44.3148, -85.6024),
                        }
                        
                        # Parse coordinates or use state center
                        if lat_str and lon_str:
                            try:
                                latitude = Decimal(lat_str)
                                longitude = Decimal(lon_str)
                            except:
                                # Use state center as fallback
                                center = STATE_CENTERS.get(state, (0, 0))
                                latitude = Decimal(str(center[0]))
                                longitude = Decimal(str(center[1]))
                        else:
                            # Use state center (for demo without full geocoding)
                            center = STATE_CENTERS.get(state, (0, 0))
                            if center == (0, 0):
                                skipped += 1
                                continue
                            latitude = Decimal(str(center[0]))
                            longitude = Decimal(str(center[1]))
                        
                        station = FuelStation(
                            opis_id=opis_id,
                            name=name,
                            address=address,
                            city=city,
                            state=state,
                            retail_price=price,
                            latitude=latitude,
                            longitude=longitude
                        )
                        stations.append(station)
                        
                    except Exception as e:
                        self.stdout.write(
                            self.style.WARNING(f'Error parsing row: {e}')
                        )
                        skipped += 1
                        continue
                
                # Bulk create
                if stations:
                    FuelStation.objects.bulk_create(
                        stations,
                        ignore_conflicts=True
                    )
                    self.stdout.write(
                        self.style.SUCCESS(
                            f'Successfully loaded {len(stations)} fuel stations'
                        )
                    )
                
                if skipped > 0:
                    self.stdout.write(
                        self.style.WARNING(f'Skipped {skipped} rows (missing data)')
                    )
                
        except FileNotFoundError:
            raise CommandError(f'File not found: {csv_file}')
        except Exception as e:
            raise CommandError(f'Error reading CSV: {e}')
