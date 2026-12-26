from .models import AuditLog


def record(*, actor, action, obj, organization=None, request=None, metadata=None):
    return AuditLog.objects.create(
        actor=actor if getattr(actor, "is_authenticated", False) else None,
        organization=organization,
        action=action,
        object_type=obj._meta.label_lower,
        object_id=str(obj.pk),
        metadata=metadata or {},
        ip_address=request.META.get("REMOTE_ADDR") if request else None,
    )
