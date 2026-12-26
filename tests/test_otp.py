from datetime import timedelta
from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import CustomUser, PhoneChallenge
from apps.accounts.otp import create_challenge, verify_challenge
from apps.accounts.tasks import deliver_phone_challenges
from apps.notifications.sms import SMSDeliveryError


class OTPTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = CustomUser.objects.create_user(username="otp", email="otp@test.uz", email_verified=True)
        cls.other = CustomUser.objects.create_user(username="other", email="other@test.uz", email_verified=True)

    def setUp(self):
        cache.clear()

    def challenge(self):
        with patch("apps.accounts.otp.secrets.randbelow", return_value=123456):
            return create_challenge(self.user, "+998901234567")

    def test_code_is_hashed_and_one_time_and_bound_to_user(self):
        challenge = self.challenge()
        self.assertNotEqual(challenge.code_digest, "123456")
        self.assertNotIn("123456", challenge.encrypted_code)
        self.assertFalse(verify_challenge(self.other, challenge.pk, "123456"))
        self.assertTrue(verify_challenge(self.user, challenge.pk, "123456"))
        self.assertFalse(verify_challenge(self.user, challenge.pk, "123456"))
        self.user.refresh_from_db()
        self.assertEqual(self.user.verified_phone, "+998901234567")

    def test_attempt_budget_persists_after_failure(self):
        challenge = self.challenge()
        for _ in range(5):
            self.assertFalse(verify_challenge(self.user, challenge.pk, "000000"))
        self.assertFalse(verify_challenge(self.user, challenge.pk, "123456"))
        challenge.refresh_from_db()
        self.assertEqual(challenge.attempts, 5)

    def test_expired_and_replaced_challenges_fail(self):
        old = self.challenge()
        new = self.challenge()
        self.assertFalse(verify_challenge(self.user, old.pk, "123456"))
        PhoneChallenge.objects.filter(pk=new.pk).update(expires_at=timezone.now()-timedelta(seconds=1))
        self.assertFalse(verify_challenge(self.user, new.pk, "123456"))

    def test_phone_cannot_be_claimed_by_two_users(self):
        self.other.verified_phone = "+998901234567"
        self.other.save()
        challenge = self.challenge()
        self.assertFalse(verify_challenge(self.user, challenge.pk, "123456"))
        challenge.refresh_from_db()
        self.assertEqual(challenge.attempts, 1)

    def test_failed_delivery_is_not_automatically_rebilled(self):
        challenge = self.challenge()
        with patch("apps.accounts.tasks.send_otp", side_effect=SMSDeliveryError) as send:
            deliver_phone_challenges()
            deliver_phone_challenges()
        send.assert_called_once()
        challenge.refresh_from_db()
        self.assertEqual(challenge.delivery_status, "failed")
        self.assertEqual(challenge.encrypted_code, "")

    @override_settings(ESKIZ_API_TOKEN="test-only")
    def test_phone_request_limit(self):
        api = APIClient()
        api.force_authenticate(self.user)
        for _ in range(5):
            self.assertEqual(api.post("/api/auth/phone/request/", {"phone": "+998901234567"}).status_code, 202)
        self.assertEqual(api.post("/api/auth/phone/request/", {"phone": "+998901234567"}).status_code, 429)
