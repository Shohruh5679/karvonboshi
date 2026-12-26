import re
import secrets
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.crypto import constant_time_compare, salted_hmac

from apps.notifications.outbox import cipher

from .models import CustomUser, PhoneChallenge


def normalize_phone(phone):
    if not isinstance(phone, str) or not re.fullmatch(r"\+?998[0-9]{9}", phone):
        raise ValueError("Telefon +998XXXXXXXXX formatida bo'lishi kerak")
    return "+" + phone.lstrip("+")


def code_digest(challenge, code):
    return salted_hmac("phone-otp", f"{challenge.pk}:{challenge.phone}:{code}", algorithm="sha256").hexdigest()


@transaction.atomic
def create_challenge(user, phone):
    user = CustomUser.objects.select_for_update().get(pk=user.pk)
    PhoneChallenge.objects.filter(user=user, consumed_at__isnull=True).update(
        consumed_at=timezone.now(), encrypted_code=""
    )
    challenge = PhoneChallenge(user=user, phone=normalize_phone(phone), expires_at=timezone.now()+timedelta(minutes=5))
    code = f"{secrets.randbelow(1000000):06d}"
    challenge.code_digest = code_digest(challenge, code)
    challenge.encrypted_code = cipher().encrypt(code.encode()).decode()
    challenge.save()
    return challenge


def verify_challenge(user, challenge_id, code):
    if not isinstance(code, str) or not re.fullmatch(r"[0-9]{6}", code):
        return False
    with transaction.atomic():
        # Same user -> challenge lock order as creation.
        user = CustomUser.objects.select_for_update().get(pk=user.pk)
        challenge = PhoneChallenge.objects.select_for_update().filter(pk=challenge_id, user=user).first()
        if not challenge or challenge.consumed_at or challenge.expires_at <= timezone.now() or challenge.attempts >= 5:
            return False
        challenge.attempts += 1
        success = constant_time_compare(challenge.code_digest, code_digest(challenge, code))
        if success:
            try:
                with transaction.atomic():
                    user.verified_phone = challenge.phone
                    user.phone = challenge.phone
                    user.save(update_fields=["phone", "verified_phone"])
            except IntegrityError:
                success = False
        if success or challenge.attempts >= 5:
            challenge.consumed_at = timezone.now()
            challenge.encrypted_code = ""
        challenge.save()
    return success
