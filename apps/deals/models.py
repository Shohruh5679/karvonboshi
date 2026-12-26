from django.conf import settings
from django.db import models

from apps.common.models import TimeStampedModel


class Offer(TimeStampedModel):
    load = models.ForeignKey("marketplace.Load", on_delete=models.CASCADE, related_name="offers")
    proposer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="offers")
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=3, default="UZS")
    message = models.TextField(blank=True)
    status = models.CharField(
        max_length=16,
        choices=[
            ("pending", "Kutilmoqda"),
            ("accepted", "Qabul qilingan"),
            ("rejected", "Rad etilgan"),
            ("withdrawn", "Qaytarilgan"),
        ],
        default="pending",
    )


class Deal(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Kutilmoqda"
        ACCEPTED = "accepted", "Qabul qilingan"
        ASSIGNED = "assigned", "Biriktirilgan"
        IN_TRANSIT = "in_transit", "Yo'lda"
        DELIVERED = "delivered", "Yetkazilgan"
        CANCELLED = "cancelled", "Bekor qilingan"

    load = models.OneToOneField("marketplace.Load", on_delete=models.PROTECT, related_name="deal")
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="customer_deals")
    carrier = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="carrier_deals")
    driver = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="assigned_deals"
    )
    vehicle = models.ForeignKey("fleet.Vehicle", null=True, blank=True, on_delete=models.PROTECT)
    offer = models.OneToOneField(Offer, null=True, blank=True, on_delete=models.SET_NULL)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    agreed_price = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=3, default="UZS")

    class Meta:
        indexes = [models.Index(fields=["status", "carrier"])]
