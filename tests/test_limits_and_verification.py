import hashlib
import os
from datetime import timedelta
from unittest import skipUnless
from unittest.mock import patch

from django.core.cache import cache
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone
from redis.exceptions import ConnectionError as RedisConnectionError

from apps.accounts.models import CustomUser, EmailVerification
from apps.common.ratelimit import allow


class EmailVerificationTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = CustomUser.objects.create_user(username="email", email="email@test.uz")
        self.token = "a-safe-test-token"
        self.verification = EmailVerification.objects.create(user=self.user,
            token=hashlib.sha256(self.token.encode()).hexdigest(), expires_at=timezone.now()+timedelta(minutes=10))
        self.url = f"/accounts/verify/{self.token}/"

    def test_link_scanner_get_does_not_consume_token(self):
        self.assertEqual(self.client.get(self.url).status_code, 200)
        self.verification.refresh_from_db()
        self.assertIsNone(self.verification.used_at)
        self.assertEqual(self.client.post(self.url).status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.email_verified)
        self.assertEqual(self.client.post(self.url).status_code, 410)


class RateLimitTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    def test_auth_fails_closed_if_redis_unavailable(self):
        with patch("apps.common.ratelimit.allow", side_effect=RedisConnectionError):
            response = self.client.post("/api/auth/login/", {})
        self.assertEqual(response.status_code, 503)

    def test_limit_returns_retry_after(self):
        with patch("apps.common.ratelimit.allow", return_value=False):
            response = self.client.post("/api/auth/login/", {})
        self.assertEqual(response.status_code, 429)
        self.assertEqual(response["Retry-After"], "60")


@skipUnless(os.environ.get("TEST_REDIS_URL"), "Dedicated Redis test service required")
@override_settings(CACHES={"default": {
    "BACKEND": "django_redis.cache.RedisCache",
    "LOCATION": os.environ.get("TEST_REDIS_URL", "redis://localhost:6379/15"),
    "OPTIONS": {"CLIENT_CLASS": "django_redis.client.DefaultClient"},
}})
class RedisLimitTests(SimpleTestCase):
    def test_lua_limit_is_shared(self):
        import uuid
        key = str(uuid.uuid4())
        self.assertTrue(allow(key, 2, 60))
        self.assertTrue(allow(key, 2, 60))
        self.assertFalse(allow(key, 2, 60))
