import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from apps.audit.services import record
from apps.notifications.outbox import enqueue_email
from apps.organizations.models import OrganizationMember

from .models import CustomUser, EmailVerification, Profile, StaffInvite


def _token_digest(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


@transaction.atomic
def register_customer(form, request):
    user = form.save()
    Profile.objects.create(user=user)
    raw_token = secrets.token_urlsafe(32)
    EmailVerification.objects.create(
        user=user,
        token=_token_digest(raw_token),
        expires_at=timezone.now() + timedelta(minutes=settings.EMAIL_VERIFICATION_TTL_MINUTES),
    )
    enqueue_email(
        subject="Karvonboshi email tasdiqlash",
        body=f"Tasdiqlash havolasi: {request.build_absolute_uri(reverse('accounts:verify-email', args=[raw_token]))}",
        recipient=user.email,
    )
    record(actor=user, action="customer_registered", obj=user, request=request)
    return user


@transaction.atomic
def create_staff_invite(*, email, role, organization, invited_by, request=None):
    if not invited_by.can_manage_staff():
        raise PermissionError("Staff taklifini yuborishga ruxsat yo'q")
    if role not in {"dispatcher", "admin"}:
        raise ValueError("Noto'g'ri staff roli")
    raw_token = secrets.token_urlsafe(32)
    invite = StaffInvite.objects.create(
        email=email.lower(),
        role=role,
        organization=organization,
        invited_by=invited_by,
        token=_token_digest(raw_token),
        expires_at=timezone.now() + timedelta(hours=settings.STAFF_INVITE_TTL_HOURS),
    )
    record(actor=invited_by, action="staff_invite_created", obj=invite, organization=organization, request=request)
    return invite, raw_token


@transaction.atomic
def accept_invite(invite, *, password, username, email, request):
    invite = StaffInvite.objects.select_for_update().get(pk=invite.pk)
    if not invite.valid or invite.email.lower() != email.lower():
        raise ValueError("Taklif yaroqsiz")
    user = CustomUser.objects.create_user(
        email=invite.email, username=username, password=password, role=invite.role, email_verified=True
    )
    Profile.objects.create(user=user)
    if invite.role == "dispatcher":
        OrganizationMember.objects.create(organization=invite.organization, user=user, role="dispatcher")
    invite.accepted_at = timezone.now()
    invite.save(update_fields=["accepted_at"])
    record(
        actor=invite.invited_by,
        action="staff_invite_accepted",
        obj=user,
        organization=invite.organization,
        request=request,
    )
    return user
