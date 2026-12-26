from django.db import transaction
from django.utils import timezone

from apps.audit.services import record
from apps.organizations.services import can_manage_org

from .models import Load, TruckAvailability


@transaction.atomic
def create_load(*, form, user, organization=None, request=None):
    if organization and not can_manage_org(user, organization.pk):
        raise PermissionError("Tashkilotga ruxsat yo'q")
    load = form.save(commit=False)
    load.owner = user
    load.organization = organization
    load.status = Load.Status.OPEN
    load.save()
    record(actor=user, action="load_created", obj=load, organization=organization, request=request)
    return load


@transaction.atomic
def cancel_load(*, load, actor, request=None):
    load = Load.objects.select_for_update().get(pk=load.pk)
    if load.owner_id != actor.id and not can_manage_org(actor, load.organization_id):
        raise PermissionError("Ruxsat yo'q")
    if load.status not in {Load.Status.OPEN}:
        raise ValueError("Yukni bekor qilib bo'lmaydi")
    load.status = Load.Status.CANCELLED
    load.save(update_fields=["status", "updated_at"])
    record(actor=actor, action="load_cancelled", obj=load, organization=load.organization, request=request)


def visible_loads(queryset=None):
    return (
        (queryset if queryset is not None else Load.objects.all())
        .filter(status=Load.Status.OPEN, expires_at__gt=timezone.now())
        .select_related("owner", "organization")
    )


def visible_trucks():
    return TruckAvailability.objects.filter(active=True, expires_at__gt=timezone.now())
