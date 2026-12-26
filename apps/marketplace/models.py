import uuid

from django.conf import settings
from django.db import models
from django.utils.text import slugify

from apps.common.models import TimeStampedModel
from apps.common.transport import TransportBodyType


class Load(TimeStampedModel):
    class Status(models.TextChoices):
        OPEN = "open", "Ochiq"
        BOOKED = "booked", "Band"
        EXPIRED = "expired", "Muddati tugagan"
        CANCELLED = "cancelled", "Bekor qilingan"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="loads")
    organization = models.ForeignKey(
        "organizations.Organization", null=True, blank=True, on_delete=models.SET_NULL, related_name="loads"
    )
    slug = models.SlugField(unique=True, max_length=180, blank=True)
    origin = models.CharField(max_length=180)
    destination = models.CharField(max_length=180)
    origin_lat = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    origin_lng = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    destination_lat = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    destination_lng = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    cargo_type = models.CharField(max_length=80)
    weight_kg = models.PositiveIntegerField()
    volume_m3 = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    body_type = models.CharField("Avtotransport turi", max_length=60, choices=TransportBodyType.choices)
    pickup_date = models.DateField()
    price = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=3, default="UZS")
    payment_type = models.CharField(max_length=32, default="bank")
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.OPEN)
    expires_at = models.DateTimeField()
    contact_visible = models.BooleanField(default=False)

    class Meta:
        indexes = [
            models.Index(fields=["status", "pickup_date"]),
            models.Index(fields=["origin", "destination"]),
            models.Index(fields=["organization", "status"]),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(f"{self.origin}-{self.destination}")[:150] or "yuk"
            self.slug = f"{base}-{uuid.uuid4().hex[:10]}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.origin} — {self.destination}"


class TruckAvailability(TimeStampedModel):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="truck_availabilities")
    organization = models.ForeignKey(
        "organizations.Organization",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="truck_availabilities",
    )
    vehicle = models.ForeignKey("fleet.Vehicle", null=True, blank=True, on_delete=models.SET_NULL)
    slug = models.SlugField(unique=True, max_length=180, blank=True)
    origin = models.CharField(max_length=180)
    destination = models.CharField(max_length=180, blank=True)
    available_date = models.DateField()
    capacity_kg = models.PositiveIntegerField()
    body_type = models.CharField("Avtotransport turi", max_length=60, choices=TransportBodyType.choices)
    load_type = models.CharField(max_length=12, choices=[("full", "To'liq"), ("partial", "Qisman")])
    active = models.BooleanField(default=True)
    expires_at = models.DateTimeField()

    class Meta:
        indexes = [models.Index(fields=["active", "available_date"]), models.Index(fields=["origin", "destination"])]

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(f"transport-{self.origin}")[:150] or "transport"
            self.slug = f"{base}-{uuid.uuid4().hex[:10]}"
        super().save(*args, **kwargs)


class SavedSearch(TimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    filters = models.JSONField(default=dict)
    alert_enabled = models.BooleanField(default=True)
