from django.conf import settings
from django.db import models

from apps.common.models import TimeStampedModel


class AIQueryLog(TimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    query = models.TextField()
    filters = models.JSONField(default=dict)
    response_summary = models.TextField(blank=True)
    feedback = models.SmallIntegerField(null=True, blank=True)
