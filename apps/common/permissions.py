from rest_framework.permissions import BasePermission

from apps.organizations.services import can_manage_org


class IsVerifiedUser(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user.is_authenticated and (request.user.is_superuser or request.user.email_verified))


class IsVerifiedOrReadOnly(BasePermission):
    def has_permission(self, request, view):
        if request.method in {"GET", "HEAD", "OPTIONS"}:
            return True
        return bool(request.user.is_authenticated and (request.user.is_superuser or request.user.email_verified))


class IsStaffRole(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user.is_authenticated and request.user.role in {"dispatcher", "admin"})


class IsObjectOwnerOrStaff(BasePermission):
    def has_object_permission(self, request, view, obj):
        return request.user.is_authenticated and (
            can_manage_org(request.user, getattr(obj, "organization_id", None))
            or getattr(obj, "owner_id", None) == request.user.id
            or getattr(obj, "customer_id", None) == request.user.id
        )
