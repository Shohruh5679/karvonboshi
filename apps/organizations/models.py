from django.conf import settings
from django.db import models

from apps.common.models import TimeStampedModel


class Organization(TimeStampedModel):
    name = models.CharField(max_length=160)
    inn = models.CharField(max_length=20, unique=True)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="owned_organizations")
    verified = models.BooleanField(default=False)

    def __str__(self):
        return self.name


class OrganizationMember(TimeStampedModel):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="members")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="organization_memberships"
    )
    role = models.CharField(
        max_length=16, choices=[("owner", "Egasi"), ("dispatcher", "Dispetcher"), ("driver", "Haydovchi")]
    )

    class Meta:
        constraints = [models.UniqueConstraint(fields=["organization", "user"], name="organization_member_unique")]
