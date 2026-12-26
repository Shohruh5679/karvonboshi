from django.conf import settings
from redis.exceptions import RedisError
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from apps.common.permissions import IsVerifiedUser
from apps.common.ratelimit import allow

from .otp import create_challenge, normalize_phone, verify_challenge


class PhoneInput(serializers.Serializer):
    phone = serializers.CharField(max_length=16)

    def validate_phone(self, value):
        try:
            return normalize_phone(value)
        except ValueError as exc:
            raise serializers.ValidationError(str(exc)) from exc


class CodeInput(serializers.Serializer):
    challenge_id = serializers.UUIDField()
    code = serializers.RegexField(r"^[0-9]{6}$")


@api_view(["POST"])
@permission_classes([IsVerifiedUser])
def request_code(request):
    serializer = PhoneInput(data=request.data)
    serializer.is_valid(raise_exception=True)
    if not settings.ESKIZ_API_TOKEN:
        return Response({"detail": "SMS xizmati sozlanmagan"}, status=503)
    phone = serializer.validated_data["phone"]
    try:
        allowed = (allow(f"otp-user:{request.user.pk}", 5, 3600)
                   and allow(f"otp-phone:{phone}", 5, 3600)
                   and allow("otp-global", settings.SMS_DAILY_LIMIT, 86400))
    except (RedisError, OSError):
        return Response({"detail": "SMS xizmati vaqtincha mavjud emas"}, status=503)
    if not allowed:
        return Response({"detail": "SMS limiti oshdi"}, status=429)
    challenge = create_challenge(request.user, phone)
    return Response({"challenge_id": str(challenge.pk), "expires_in": 300}, status=202)


@api_view(["POST"])
@permission_classes([IsVerifiedUser])
def verify_code(request):
    serializer = CodeInput(data=request.data)
    serializer.is_valid(raise_exception=True)
    success = verify_challenge(request.user, **serializer.validated_data)
    return Response({"verified": success}, status=200 if success else 400)
