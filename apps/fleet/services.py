from django.db import transaction

from apps.audit.services import record
from apps.organizations.services import can_manage_org

from .models import Vehicle


@transaction.atomic
def update_vehicle_status(*, vehicle, status, actor, request=None):
    vehicle = Vehicle.objects.select_for_update().get(pk=vehicle.pk)
    if not can_manage_org(actor, vehicle.organization_id):
        raise PermissionError("Avtoparkga ruxsat yo'q")
    if status not in Vehicle.Status.values:
        raise ValueError("Noto'g'ri status")
    vehicle.status = status
    vehicle.save(update_fields=["status", "updated_at"])
    record(
        actor=actor,
        action="vehicle_status_changed",
        obj=vehicle,
        organization=vehicle.organization,
        request=request,
        metadata={"status": status},
    )
