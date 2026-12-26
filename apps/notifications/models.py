from django.conf import settings
from django.db import models

from apps.common.models import TimeStampedModel


class NotificationPreference(TimeStampedModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    email_enabled = models.BooleanField(default=True)
    telegram_enabled = models.BooleanField(default=False)
    in_app_enabled = models.BooleanField(default=True)


class Notification(TimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    kind = models.CharField(max_length=50)
    title = models.CharField(max_length=160)
    body = models.TextField()
    payload = models.JSONField(default=dict)
    read_at = models.DateTimeField(null=True, blank=True)


class EmailOutbox(TimeStampedModel):
    encrypted_payload = models.TextField()
    status = models.CharField(max_length=16, default="pending", choices=[
        ("pending", "Pending"), ("sent", "Sent"), ("failed", "Failed")
    ])
    attempts = models.PositiveSmallIntegerField(default=0)
    available_at = models.DateTimeField()
    sent_at = models.DateTimeField(null=True, blank=True)
    error_type = models.CharField(max_length=100, blank=True)

    class Meta:
        indexes = [models.Index(fields=["status", "available_at"])]
