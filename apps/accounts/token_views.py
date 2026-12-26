import json

from django.conf import settings
from django.contrib.auth import authenticate
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.middleware.csrf import get_token, rotate_token
from django.utils import timezone
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_GET, require_POST
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from .models import AuthSession
from .tokens import issue_tokens, rotate_tokens


def cookie_response(pair):
    response = JsonResponse({"detail": "ok"})
    response["Cache-Control"] = "no-store"
    for name, value, path, age in (
        ("access_token", pair[0], "/api/", 300),
        ("refresh_token", pair[1], "/api/auth/", 7 * 86400),
    ):
        response.set_cookie(name, value, max_age=age, path=path, httponly=True,
                            secure=settings.SESSION_COOKIE_SECURE, samesite="Strict")
    return response


@require_GET
def csrf(request):
    response = JsonResponse({"csrfToken": get_token(request)})
    response["Cache-Control"] = "no-store"
    return response


@require_POST
@csrf_protect
def login(request):
    try:
        data = json.loads(request.body)
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({"detail": "Noto'g'ri JSON"}, status=400)
    if not isinstance(data, dict) or not all(isinstance(data.get(k), str) for k in ("email", "password")):
        return JsonResponse({"detail": "Email va parol kerak"}, status=400)
    user = authenticate(request, username=data["email"], password=data["password"])
    if not user or not user.is_active or not (user.email_verified or user.is_superuser):
        return JsonResponse({"detail": "Kirish rad etildi"}, status=401)
    rotate_token(request)
    return cookie_response(issue_tokens(user))


@require_POST
@csrf_protect
def refresh(request):
    try:
        pair = rotate_tokens(request.COOKIES.get("refresh_token", ""))
    except (TokenError, ValidationError, ValueError):
        pair = None
    if not pair:
        return JsonResponse({"detail": "Sessiya tugagan"}, status=401)
    return cookie_response(pair)


@require_POST
@csrf_protect
def logout(request):
    try:
        token = RefreshToken(request.COOKIES.get("refresh_token", ""))
        AuthSession.objects.filter(pk=token.get("sid")).update(revoked_at=timezone.now())
    except (TokenError, ValidationError, ValueError):
        pass
    response = JsonResponse({"detail": "ok"})
    response["Cache-Control"] = "no-store"
    response.delete_cookie("access_token", path="/api/", samesite="Strict")
    response.delete_cookie("refresh_token", path="/api/auth/", samesite="Strict")
    return response
