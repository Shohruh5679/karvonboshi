import hashlib
from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.tokens import RefreshToken

from .models import AuthSession


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def token_pair(session):
    token = RefreshToken.for_user(session.user)
    token["sid"] = str(session.pk)
    # Rotation does not extend the session's absolute lifetime.
    token["exp"] = int(session.expires_at.timestamp())
    raw = str(token)
    session.refresh_digest = digest(raw)
    session.save(update_fields=["refresh_digest", "updated_at"])
    return str(token.access_token), raw


@transaction.atomic
def issue_tokens(user):
    session = AuthSession.objects.create(
        user=user, expires_at=timezone.now() + timedelta(days=7), password_digest=digest(user.password)
    )
    return token_pair(session)


def rotate_tokens(raw):
    token = RefreshToken(raw)
    # Return a failure after the transaction commits, so replay revocation persists.
    with transaction.atomic():
        session = AuthSession.objects.select_for_update().select_related("user").filter(pk=token.get("sid")).first()
        if not session or session.revoked_at or session.expires_at <= timezone.now():
            return None
        if (session.refresh_digest != digest(raw) or not session.user.is_active
                or session.password_digest != digest(session.user.password)):
            session.revoked_at = timezone.now()
            session.save(update_fields=["revoked_at", "updated_at"])
            return None
        return token_pair(session)


class CookieJWTAuthentication(JWTAuthentication):
    def authenticate(self, request):
        header = self.get_header(request)
        raw = self.get_raw_token(header) if header is not None else request.COOKIES.get("access_token")
        if raw is None:
            return None
        token = self.get_validated_token(raw)
        user = self.get_user(token)
        if not AuthSession.objects.filter(
            pk=token.get("sid"), user=user, revoked_at__isnull=True,
            expires_at__gt=timezone.now(), password_digest=digest(user.password)
        ).exists():
            raise AuthenticationFailed("Sessiya tugagan")
        if header is None:
            SessionAuthentication().enforce_csrf(request)
        return user, token
