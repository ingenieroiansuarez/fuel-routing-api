"""
Script to geocode fuel stations from CSV.
Run ONCE before using the API to add lat/lon to stations.

Usage:
    python geocode_stations.py
"""
import csv
import time
import requests
from decimal import Decimal
from pathlib import Path
import sys
import os

# Add parent directory to path for Django imports
sys.path.append(str(Path(__file__).parent.parent))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'fuel_routing.settings')

import django
django.setup()

from routing_api.models import FuelStation


def geocode_address(address, city, state):
    """
    Geocode address using Nominatim (OpenStreetMap).
    Free tier: 1 request/second.
    
    Returns: (latitude, longitude) or (None, None)
    """
    # Build full address
    full_address = f"{address}, {city}, {state}, USA"
    
    url = "https://nominatim.openstreetmap.org/search"
    params = {
        'q': full_address,
        'format': 'json',
        'limit': 1,
        'countrycodes': 'us'
    }
    headers = {
        'User-Agent': 'FuelRoutingAPI/1.0'
    }
    
    try:
        response = requests.get(url, params=params, headers=headers, timeout=5)
        response.raise_for_status()
        results = response.json()
        
        if results:
            lat = results[0]['lat']
            lon = results[0]['lon']
            return (Decimal(lat), Decimal(lon))
        
        return (None, None)
        
    except Exception as e:
        print(f"  Error geocoding: {e}")
        return (None, None)


def load_and_geocode_stations(csv_path, batch_size=100, max_stations=None):
    """
    Load stations from CSV, geocode them, and save to database.
    
    Args:
        csv_path: Path to CSV file
        batch_size: Save to DB every N stations
        max_stations: Limit for testing (None = all)
    """
    csv_path = Path(csv_path)
    
    if not csv_path.exists():
        print(f"Error: CSV file not found: {csv_path}")
        return
    
    print(f"Loading stations from: {csv_path}")
    print(f"Total stations in CSV: 8,151")
    if max_stations:
        print(f"Processing only first {max_stations} (test mode)")
    print("\nThis will take ~2-3 hours due to rate limiting (1 req/sec)")
    print("You can stop anytime (Ctrl+C) and resume later.\n")
    
    # Clear existing stations
    existing = FuelStation.objects.count()
    if existing > 0:
        response = input(f"Delete {existing} existing stations? (y/n): ")
        if response.lower() == 'y':
            FuelStation.objects.all().delete()
            print(f"Deleted {existing} stations\n")
    
    stations_batch = []
    processed = 0
    geocoded = 0
    skipped = 0
    
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        
        for i, row in enumerate(reader, 1):
            if max_stations and i > max_stations:
                break
            
            try:
                opis_id = row['OPIS Truckstop ID'].strip()
                name = row['Truckstop Name'].strip()
                address = row['Address'].strip()
                city = row['City'].strip()
                state = row['State'].strip()
                price_str = row['Retail Price'].strip()
                
                # Validate required fields
                if not all([opis_id, name, city, state, price_str]):
                    skipped += 1
                    continue
                
                # Parse price
                try:
                    price = Decimal(price_str)
                except:
                    skipped += 1
                    continue
                
                # Check if already exists
                if FuelStation.objects.filter(opis_id=opis_id).exists():
                    print(f"  [{i}] Skipping duplicate: {opis_id}")
                    skipped += 1
                    continue
                
                # Geocode
                print(f"[{i}/{8151}] Geocoding: {name}, {city}, {state}...")
                lat, lon = geocode_address(address, city, state)
                
                if lat and lon:
                    station = FuelStation(
                        opis_id=opis_id,
                        name=name,
                        address=address,
                        city=city,
                        state=state,
                        retail_price=price,
                        latitude=lat,
                        longitude=lon
                    )
                    stations_batch.append(station)
                    geocoded += 1
                    print(f"  ✓ Success: {lat}, {lon}")
                else:
                    print(f"  ✗ Failed to geocode")
                    skipped += 1
                
                processed += 1
                
                # Save batch
                if len(stations_batch) >= batch_size:
                    FuelStation.objects.bulk_create(stations_batch, ignore_conflicts=True)
                    print(f"\n💾 Saved batch of {len(stations_batch)} stations")
                    print(f"   Total: {geocoded} geocoded, {skipped} skipped\n")
                    stations_batch = []
                
                # Rate limiting: 1 request/second
                time.sleep(1.1)
                
            except KeyboardInterrupt:
                print("\n\n⚠️  Interrupted by user")
                break
            except Exception as e:
                print(f"  Error processing row {i}: {e}")
                skipped += 1
                continue
        
        # Save remaining
        if stations_batch:
            FuelStation.objects.bulk_create(stations_batch, ignore_conflicts=True)
            print(f"\n💾 Saved final batch of {len(stations_batch)} stations")
    
    print(f"\n{'='*60}")
    print(f"COMPLETE!")
    print(f"{'='*60}")
    print(f"Processed: {processed}")
    print(f"Geocoded successfully: {geocoded}")
    print(f"Skipped: {skipped}")
    print(f"Total in database: {FuelStation.objects.count()}")


if __name__ == '__main__':
    csv_path = Path(__file__).parent / 'data' / 'fuel-prices-for-be-assessment (1).csv'
    
    print("="*60)
    print("FUEL STATION GEOCODER")
    print("="*60)
    print("\nOptions:")
    print("1. Geocode ALL 8,151 stations (~2-3 hours)")
    print("2. Test mode (first 50 stations, ~1 minute)")
    print("3. Cancel")
    
    choice = input("\nChoose option (1/2/3): ").strip()
    
    if choice == '1':
        load_and_geocode_stations(csv_path)
    elif choice == '2':
        load_and_geocode_stations(csv_path, max_stations=50)
    else:
        print("Cancelled")
