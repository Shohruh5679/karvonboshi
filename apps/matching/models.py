from django.db import models

from apps.common.models import TimeStampedModel


class Match(TimeStampedModel):
    load = models.ForeignKey("marketplace.Load", on_delete=models.CASCADE, related_name="matches")
    truck = models.ForeignKey("marketplace.TruckAvailability", on_delete=models.CASCADE, related_name="matches")
    score = models.DecimalField(max_digits=5, decimal_places=2)
    reasons = models.JSONField(default=list)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["load", "truck"], name="load_truck_match_unique")]
