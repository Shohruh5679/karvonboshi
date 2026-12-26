from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.common.models import TimeStampedModel

from .storage import private_storage


def private_document_path(instance, filename):
    return f"private/documents/{instance.owner_id}/{Path(filename).name}"


def validate_document(value):
    allowed = {
        ".pdf": "application/pdf",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
    }
    if value.size > 10 * 1024 * 1024:
        raise ValidationError("Fayl hajmi 10 MB dan oshmasin.")
    suffix = Path(value.name).suffix.lower()
    expected_mime_type = allowed.get(suffix)
    if not expected_mime_type:
        raise ValidationError("Fayl kengaytmasi noto'g'ri.")
    uploaded_mime_type = getattr(value, "content_type", None)
    if uploaded_mime_type and uploaded_mime_type != expected_mime_type:
        raise ValidationError("Fayl turi va kengaytmasi bir-biriga mos emas.")
    # Browser-provided MIME values can be forged. Validate the common file
    # signatures too; production storage can additionally attach AV scanning.
    header = value.read(12)
    value.seek(0)
    expected_signatures = {
        "application/pdf": (b"%PDF-",),
        "image/jpeg": (b"\xff\xd8\xff",),
        "image/png": (b"\x89PNG\r\n\x1a\n",),
    }
    if not header.startswith(expected_signatures[expected_mime_type]):
        raise ValidationError("Fayl tarkibi ko'rsatilgan turga mos emas.")
    return expected_mime_type


class VerificationRequest(TimeStampedModel):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="verification_requests")
    organization = models.ForeignKey("organizations.Organization", null=True, blank=True, on_delete=models.CASCADE)
    vehicle = models.ForeignKey("fleet.Vehicle", null=True, blank=True, on_delete=models.CASCADE)
    kind = models.CharField(
        max_length=16, choices=[("driver", "Haydovchi"), ("company", "Kompaniya"), ("vehicle", "Transport")]
    )
    status = models.CharField(
        max_length=16,
        choices=[("pending", "Kutilmoqda"), ("approved", "Tasdiqlangan"), ("rejected", "Rad etilgan")],
        default="pending",
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="reviews_done"
    )
    review_note = models.TextField(blank=True)


class PrivateDocument(TimeStampedModel):
    request = models.ForeignKey(VerificationRequest, on_delete=models.CASCADE, related_name="documents")
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    file = models.FileField(upload_to=private_document_path, validators=[validate_document], storage=private_storage)
    mime_type = models.CharField(max_length=100)
    size = models.PositiveIntegerField()

    def clean(self):
        super().clean()
        if self.request_id and self.owner_id != self.request.owner_id:
            raise ValidationError("Hujjat egasi verifikatsiya so'rovi egasiga mos bo'lishi kerak.")
        if self.file:
            detected_mime_type = validate_document(self.file)
            if self.mime_type and self.mime_type != detected_mime_type:
                raise ValidationError({"mime_type": "Hujjatning MIME turi fayl tarkibiga mos emas."})

    def save(self, *args, **kwargs):
        # Documents can also be created by scripts/admin inlines, not only
        # through a ModelForm. Keep validation as a model-level invariant.
        self.full_clean()
        return super().save(*args, **kwargs)
