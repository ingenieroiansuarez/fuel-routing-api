from django.db import models

class FuelStation(models.Model):
    opis_id = models.CharField(max_length=50, unique=True, db_index=True)
    name = models.CharField(max_length=255)
    address = models.CharField(max_length=255)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=2, db_index=True)
    retail_price = models.DecimalField(max_digits=5, decimal_places=3)
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    
    class Meta:
        indexes = [
            models.Index(fields=['latitude', 'longitude']),
        ]
        ordering = ['retail_price']
    
    def __str__(self):
        return f"{self.name} - {self.city}, {self.state}"

class RouteCache(models.Model):
    origin = models.CharField(max_length=200)
    destination = models.CharField(max_length=200)
    distance_miles = models.DecimalField(max_digits=10, decimal_places=2)
    route_geometry = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = [['origin', 'destination']]
        indexes = [
            models.Index(fields=['origin', 'destination']),
            models.Index(fields=['-created_at']),
        ]
    
    def __str__(self):
        return f"{self.origin} → {self.destination} ({self.distance_miles} mi)"
