from datetime import timedelta
from smtplib import SMTPException
from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import AuthSession, CustomUser
from apps.accounts.tokens import issue_tokens, rotate_tokens
from apps.deals.models import Offer
from apps.deals.services import accept_offer, transition_deal, visible_deals
from apps.marketplace.models import Load
from apps.marketplace.services import cancel_load
from apps.notifications.models import EmailOutbox
from apps.notifications.outbox import enqueue_email
from apps.notifications.tasks import deliver_email_outbox
from apps.organizations.models import Organization, OrganizationMember


class TenantTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = CustomUser.objects.create_user(username="owner", email="owner@test.uz", email_verified=True)
        cls.dispatcher = CustomUser.objects.create_user(username="dispatch", email="dispatch@test.uz", role="dispatcher", email_verified=True)
        cls.org = Organization.objects.create(owner=cls.owner, name="Tenant", inn="100")
        cls.load = Load.objects.create(owner=cls.owner, organization=cls.org, origin="A", destination="B",
            weight_kg=100, price=100, pickup_date=timezone.localdate(), expires_at=timezone.now()+timedelta(days=1))
        offer = Offer.objects.create(load=cls.load, proposer=cls.owner, amount=100)
        cls.deal = accept_offer(offer=offer, actor=cls.owner)

    def test_dispatcher_without_membership_cannot_access_or_transition(self):
        self.assertFalse(visible_deals(self.dispatcher).exists())
        with self.assertRaises(PermissionError):
            transition_deal(deal=self.deal, target="accepted", actor=self.dispatcher)
        api = APIClient()
        api.force_authenticate(self.dispatcher)
        self.assertEqual(api.get(f"/api/deals/{self.deal.pk}/").status_code, 404)
        self.assertEqual(api.patch(f"/api/loads/{self.load.pk}/", {"price": "1"}).status_code, 403)

    def test_dispatcher_membership_is_required(self):
        OrganizationMember.objects.create(organization=self.org, user=self.dispatcher, role="dispatcher")
        self.assertTrue(visible_deals(self.dispatcher).filter(pk=self.deal.pk).exists())
        result = transition_deal(deal=self.deal, target="accepted", actor=self.dispatcher)
        self.assertEqual(result.status, "accepted")

    def test_driver_membership_does_not_grant_management(self):
        OrganizationMember.objects.create(organization=self.org, user=self.dispatcher, role="driver")
        with self.assertRaises(PermissionError):
            cancel_load(load=self.load, actor=self.dispatcher)


class TokenTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = CustomUser.objects.create_user(username="token", email="token@test.uz",
            password="Very-strong-password-123", email_verified=True)

    def setUp(self):
        cache.clear()

    def test_replay_revokes_entire_family_including_new_access(self):
        _, refresh = issue_tokens(self.user)
        newer = rotate_tokens(refresh)
        self.assertIsNotNone(newer)
        self.assertIsNone(rotate_tokens(refresh))
        self.assertIsNone(rotate_tokens(newer[1]))
        api = APIClient()
        api.credentials(HTTP_AUTHORIZATION=f"Bearer {newer[0]}")
        self.assertEqual(api.get("/api/deals/").status_code, 401)

    def test_password_change_revokes_refresh(self):
        _, refresh = issue_tokens(self.user)
        self.user.set_password("A-new-strong-password-234")
        self.user.save()
        self.assertIsNone(rotate_tokens(refresh))

    @override_settings(SESSION_COOKIE_SECURE=True)
    def test_login_cookie_security_and_csrf(self):
        api = APIClient(enforce_csrf_checks=True)
        data = {"email": self.user.email, "password": "Very-strong-password-123"}
        self.assertEqual(api.post("/api/auth/login/", data, format="json").status_code, 403)
        csrf = api.get("/api/auth/csrf/").json()["csrfToken"]
        response = api.post("/api/auth/login/", data, format="json", HTTP_X_CSRFTOKEN=csrf)
        self.assertEqual(response.status_code, 200)
        for name in ("access_token", "refresh_token"):
            self.assertTrue(response.cookies[name]["httponly"])
            self.assertTrue(response.cookies[name]["secure"])
        self.assertNotIn("access", response.json())
        self.assertEqual(api.post("/api/auth/refresh/").status_code, 403)
        self.assertEqual(api.post("/api/loads/", {}, format="json").status_code, 403)
        csrf = api.get("/api/auth/csrf/").json()["csrfToken"]
        self.assertEqual(api.post("/api/auth/logout/", HTTP_X_CSRFTOKEN=csrf).status_code, 200)
        self.assertIsNotNone(AuthSession.objects.get().revoked_at)


class OutboxTests(TestCase):
    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_encrypted_outbox_is_sent_once_and_payload_removed(self):
        item = enqueue_email(subject="Verify", body="secret-token", recipient="a@test.uz")
        self.assertNotIn("secret-token", item.encrypted_payload)
        self.assertEqual(deliver_email_outbox(), 1)
        self.assertEqual(deliver_email_outbox(), 0)
        item.refresh_from_db()
        self.assertEqual(item.encrypted_payload, "")

    def test_failure_is_retried_without_leaking_provider_message(self):
        item = enqueue_email(subject="Verify", body="secret", recipient="a@test.uz")
        with patch("apps.notifications.tasks.send_mail", side_effect=SMTPException("credential-value")):
            self.assertEqual(deliver_email_outbox(), 0)
        item.refresh_from_db()
        self.assertEqual(item.status, "pending")
        self.assertEqual(item.attempts, 1)
        self.assertEqual(item.error_type, "SMTPException")
        self.assertGreater(item.available_at, timezone.now())

    def test_transaction_rollback_does_not_enqueue(self):
        from django.db import transaction
        with self.assertRaises(ValueError), transaction.atomic():
            enqueue_email(subject="Verify", body="secret", recipient="a@test.uz")
            raise ValueError("rollback")
        self.assertEqual(EmailOutbox.objects.count(), 0)
