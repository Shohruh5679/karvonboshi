from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone

from apps.common.models import TimeStampedModel


class CustomUser(AbstractUser):
    class Role(models.TextChoices):
        CUSTOMER = "customer", "Mijoz"
        SHIPPER = "shipper", "Yuk egasi"
        CARRIER = "carrier", "Tashuvchi"
        SUPPORT = "support", "Yordam xizmati"
        DRIVER = "driver", "Haydovchi"
        DISPATCHER = "dispatcher", "Dispetcher"
        ADMIN = "admin", "Administrator"

    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=32, blank=True)
    verified_phone = models.CharField(max_length=16, unique=True, null=True, blank=True)
    role = models.CharField(max_length=16, choices=Role.choices, default=Role.CUSTOMER)
    email_verified = models.BooleanField(default=False)
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    def can_manage_staff(self):
        return self.is_authenticated and self.is_active and (self.is_superuser or self.role == self.Role.ADMIN)


class Profile(TimeStampedModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    city = models.CharField(max_length=100, blank=True)
    avatar = models.ImageField(upload_to="avatars/", blank=True)


class EmailVerification(TimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="email_tokens")
    # Only a SHA-256 digest of the one-time token is persisted.
    token = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)

    @property
    def valid(self):
        return self.used_at is None and self.expires_at > timezone.now()


class StaffInvite(TimeStampedModel):
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=16, choices=[("dispatcher", "Dispetcher"), ("admin", "Administrator")])
    organization = models.ForeignKey("organizations.Organization", on_delete=models.CASCADE)
    invited_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    # Only the digest is stored; the raw invite token appears once in email.
    token = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    accepted_at = models.DateTimeField(null=True, blank=True)

    @property
    def valid(self):
        return self.accepted_at is None and self.expires_at > timezone.now()


class AuthSession(TimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="token_sessions")
    refresh_digest = models.CharField(max_length=64)
    password_digest = models.CharField(max_length=64)
    expires_at = models.DateTimeField(db_index=True)
    revoked_at = models.DateTimeField(null=True, blank=True)


class PhoneChallenge(TimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    phone = models.CharField(max_length=16)
    code_digest = models.CharField(max_length=64)
    encrypted_code = models.TextField(blank=True)
    expires_at = models.DateTimeField(db_index=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    consumed_at = models.DateTimeField(null=True, blank=True)
    delivery_status = models.CharField(max_length=16, default="pending")
