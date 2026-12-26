from django.db import transaction

from apps.audit.services import record
from apps.organizations.services import is_platform_admin

from .models import VerificationRequest


@transaction.atomic
def review(*, request_obj, decision, actor, note="", request=None):
    if not is_platform_admin(actor):
        raise PermissionError("Moderatsiya huquqi yo'q")
    request_obj = VerificationRequest.objects.select_for_update().get(pk=request_obj.pk)
    if request_obj.owner_id == actor.pk:
        raise PermissionError("O'z hujjatingizni tasdiqlash mumkin emas")
    if request_obj.status != "pending" or decision not in {"approved", "rejected"}:
        raise ValueError("Noto'g'ri ko'rib chiqish")
    request_obj.status = decision
    request_obj.reviewed_by = actor
    request_obj.review_note = note
    request_obj.save()
    record(
        actor=actor,
        action=f"verification_{decision}",
        obj=request_obj,
        organization=request_obj.organization,
        request=request,
    )
