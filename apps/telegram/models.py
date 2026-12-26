from django.conf import settings
from django.db import models

from apps.common.models import TimeStampedModel


class TelegramAccount(TimeStampedModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="telegram_account")
    telegram_id = models.BigIntegerField(unique=True)
    username = models.CharField(max_length=80, blank=True)
    opted_in = models.BooleanField(default=False)


class ImportedLoad(TimeStampedModel):
    telegram_message_id = models.BigIntegerField(unique=True)
    raw_payload = models.JSONField()
    status = models.CharField(max_length=16, default="pending")
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
