from django.conf import settings
from django.db import models

from apps.common.models import TimeStampedModel
from apps.common.transport import TransportBodyType


class Vehicle(TimeStampedModel):
    class Status(models.TextChoices):
        AVAILABLE = "available", "Bo'sh"
        ON_ROUTE = "on_route", "Reysda"
        MAINTENANCE = "maintenance", "Ta'mirda"
        OFFLINE = "offline", "Faol emas"

    organization = models.ForeignKey("organizations.Organization", on_delete=models.CASCADE, related_name="vehicles")
    driver = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="vehicles"
    )
    plate_number = models.CharField(max_length=20, unique=True)
    brand = models.CharField(max_length=80)
    body_type = models.CharField("Avtotransport turi", max_length=60, choices=TransportBodyType.choices)
    capacity_kg = models.PositiveIntegerField()
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.AVAILABLE)
    next_maintenance_at = models.DateField(null=True, blank=True)


class DriverProfile(TimeStampedModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="driver_profile")
    organization = models.ForeignKey("organizations.Organization", null=True, blank=True, on_delete=models.SET_NULL)
    license_number = models.CharField(max_length=64)
    experience_years = models.PositiveSmallIntegerField(default=0)
    approved_at = models.DateTimeField(null=True, blank=True)


class VehicleLocation(TimeStampedModel):
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name="locations")
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    recorded_at = models.DateTimeField()

    class Meta:
        indexes = [models.Index(fields=["vehicle", "recorded_at"])]


class MaintenanceRecord(TimeStampedModel):
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name="maintenance_records")
    due_date = models.DateField()
    completed_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)
