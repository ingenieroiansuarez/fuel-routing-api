"""
Management command to load sample fuel stations for testing.

Usage:
    python manage.py load_sample_stations
"""
from django.core.management.base import BaseCommand
from routing_api.models import FuelStation
from routing_api.sample_data import SAMPLE_STATIONS
from decimal import Decimal


class Command(BaseCommand):
    help = 'Load sample fuel stations for testing'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing stations before loading'
        )
    
    def handle(self, *args, **options):
        clear = options['clear']
        
        if clear:
            count = FuelStation.objects.count()
            FuelStation.objects.all().delete()
            self.stdout.write(
                self.style.WARNING(f'Deleted {count} existing stations')
            )
        
        stations = []
        for data in SAMPLE_STATIONS:
            station = FuelStation(
                opis_id=data['opis_id'],
                name=data['name'],
                address=data['address'],
                city=data['city'],
                state=data['state'],
                retail_price=Decimal(data['retail_price']),
                latitude=Decimal(data['latitude']),
                longitude=Decimal(data['longitude'])
            )
            stations.append(station)
        
        FuelStation.objects.bulk_create(stations, ignore_conflicts=True)
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully loaded {len(stations)} sample fuel stations'
            )
        )
