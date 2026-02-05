from rest_framework import serializers

class RouteRequestSerializer(serializers.Serializer):
    origin = serializers.CharField(max_length=200, required=True)
    destination = serializers.CharField(max_length=200, required=True)
    
    def validate(self, attrs):
        if attrs['origin'].strip().lower() == attrs['destination'].strip().lower():
            raise serializers.ValidationError(
                "Origin and destination must be different"
            )
        return attrs

class FuelStopSerializer(serializers.Serializer):
    order = serializers.IntegerField()
    at_mile = serializers.FloatField()
    station_name = serializers.CharField()
    city = serializers.CharField()
    state = serializers.CharField()
    price_per_gallon = serializers.DecimalField(max_digits=5, decimal_places=3)
    gallons = serializers.FloatField()
    cost = serializers.FloatField()

class FuelPlanSerializer(serializers.Serializer):
    total_gallons = serializers.FloatField()
    total_cost_usd = serializers.FloatField()
    stops = FuelStopSerializer(many=True)

class RouteResponseSerializer(serializers.Serializer):
    origin = serializers.CharField()
    destination = serializers.CharField()
    distance_miles = serializers.FloatField()
    route_geometry = serializers.JSONField()
    fuel_plan = FuelPlanSerializer()
