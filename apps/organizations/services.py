from django.db.models import Q

from .models import Organization


def is_platform_admin(user):
    return bool(user.is_authenticated and user.is_active and (user.is_superuser or user.role == "admin"))


def managed_organizations(user):
    if not user.is_authenticated or not user.is_active:
        return Organization.objects.none()
    if is_platform_admin(user):
        return Organization.objects.all()
    return Organization.objects.filter(
        Q(owner=user) | Q(members__user=user, members__role__in=["owner", "dispatcher"])
    ).distinct()


def can_manage_org(user, organization_id):
    return is_platform_admin(user) or bool(
        organization_id and managed_organizations(user).filter(pk=organization_id).exists()
    )


def has_org_access(user, organization):
    if not user.is_authenticated or not user.is_active:
        return False
    return bool(organization and (
        is_platform_admin(user) or organization.owner_id == user.id
        or organization.members.filter(user=user).exists()
    ))
