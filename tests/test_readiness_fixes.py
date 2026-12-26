import os
import subprocess
import sys
from datetime import timedelta
from unittest.mock import patch

from channels.db import database_sync_to_async
from channels.testing import WebsocketCommunicator
from django.contrib import admin
from django.contrib.auth.models import Permission
from django.test import RequestFactory, SimpleTestCase, TestCase, TransactionTestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import CustomUser
from apps.ai_dispatcher.services import parse_query
from apps.audit.models import AuditLog
from apps.deals.models import Deal
from apps.marketplace.forms import LoadForm
from apps.marketplace.models import Load, TruckAvailability
from apps.messaging.consumers import ChatConsumer
from apps.messaging.models import Conversation
from apps.organizations.models import Organization, OrganizationMember
from apps.verification.models import PrivateDocument, VerificationRequest


class MarketplaceValidationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = CustomUser.objects.create_user(username="validation", email="validation@test.uz", email_verified=True)

    def payload(self):
        return {
            "origin": "Toshkent", "destination": "Buxoro", "cargo_type": "Uskuna",
            "weight_kg": 1000, "volume_m3": "5", "body_type": "tent", "price": "1000",
            "currency": "UZS", "payment_type": "bank", "pickup_date": timezone.localdate().isoformat(),
            "expires_at": (timezone.now() + timedelta(days=2)).isoformat(),
        }

    def test_html_and_api_reject_invalid_values(self):
        api = APIClient()
        api.force_authenticate(self.owner)
        invalid = {"price": "-1", "weight_kg": 0, "volume_m3": "-1",
                   "pickup_date": (timezone.localdate() - timedelta(days=1)).isoformat(),
                   "expires_at": (timezone.now() - timedelta(minutes=1)).isoformat()}
        for field, value in invalid.items():
            with self.subTest(field=field):
                data = self.payload() | {field: value}
                form = LoadForm(data=data)
                self.assertFalse(form.is_valid())
                self.assertIn(field, form.errors)
                response = api.post("/api/loads/", data, format="json")
                self.assertEqual(response.status_code, 400)
                self.assertIn(field, response.data)
        self.assertFalse(Load.objects.exists())

    def test_api_changes_are_audited_and_booked_load_cannot_change(self):
        api = APIClient()
        api.force_authenticate(self.owner)
        response = api.post("/api/loads/", self.payload(), format="json")
        self.assertEqual(response.status_code, 201)
        pk = response.data["id"]
        url = f"/api/loads/{pk}/"
        self.assertEqual(api.patch(url, {"price": "1200"}).status_code, 200)
        Load.objects.filter(pk=pk).update(status=Load.Status.BOOKED)
        self.assertEqual(api.patch(url, {"price": "1"}).status_code, 400)
        self.assertEqual(api.delete(url).status_code, 400)
        Load.objects.filter(pk=pk).update(status=Load.Status.OPEN)
        self.assertEqual(api.delete(url).status_code, 204)
        self.assertCountEqual(AuditLog.objects.filter(object_id=pk).values_list("action", flat=True),
                              ["load_created", "load_updated", "load_deleted"])

    def test_expired_trucks_are_hidden_from_html_and_api(self):
        expired = TruckAvailability.objects.create(
            owner=self.owner, origin="Toshkent", available_date=timezone.localdate(), capacity_kg=2000,
            body_type="tent", load_type="full", expires_at=timezone.now() - timedelta(seconds=1),
        )
        self.assertEqual(self.client.get("/trucks/").context["page_obj"].paginator.count, 0)
        self.assertEqual(self.client.get(f"/trucks/{expired.slug}/").status_code, 404)
        self.assertEqual(self.client.get("/api/trucks/").json()["count"], 0)
        self.assertEqual(self.client.get(f"/api/trucks/{expired.pk}/").status_code, 404)


class AdministrationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.moderator = CustomUser.objects.create_superuser(username="moderator", email="moderator@test.uz")
        cls.owner = CustomUser.objects.create_user(username="requester", email="requester@test.uz", email_verified=True)
        cls.verification = VerificationRequest.objects.create(owner=cls.owner, kind="driver")

    def setUp(self):
        self.client.force_login(self.moderator)

    def test_audit_history_is_read_only_even_for_superuser(self):
        event = AuditLog.objects.create(actor=self.owner, action="test", object_type="test", object_id="1")
        url = f"/admin/audit/auditlog/{event.pk}/"
        self.assertEqual(self.client.post(url + "delete/", {"post": "yes"}).status_code, 403)
        self.assertEqual(self.client.post(url + "change/", {"organization": ""}).status_code, 403)
        self.assertTrue(AuditLog.objects.filter(pk=event.pk).exists())

    def test_verification_admin_uses_audited_review_and_rejects_self_approval(self):
        own = VerificationRequest.objects.create(owner=self.moderator, kind="driver")
        response = self.client.post("/admin/verification/verificationrequest/", {
            "action": "approve", "_selected_action": [str(self.verification.pk), str(own.pk)],
        })
        self.assertEqual(response.status_code, 302)
        self.verification.refresh_from_db()
        own.refresh_from_db()
        self.assertEqual(self.verification.status, "approved")
        self.assertEqual(self.verification.reviewed_by, self.moderator)
        self.assertEqual(own.status, "pending")
        self.assertEqual(AuditLog.objects.filter(action="verification_approved").count(), 1)
        response = self.client.post(f"/admin/verification/verificationrequest/{own.pk}/change/", {"status": "approved"})
        self.assertEqual(response.status_code, 403)

    def test_support_with_model_permissions_cannot_browse_kyc_admin(self):
        support = CustomUser.objects.create_user(username="support", email="support@test.uz", role="support", is_staff=True)
        support.user_permissions.set(Permission.objects.filter(content_type__app_label="verification"))
        request = RequestFactory().get("/admin/")
        request.user = support
        for model in (VerificationRequest, PrivateDocument):
            self.assertFalse(admin.site._registry[model].has_view_permission(request))

    def test_dispatcher_html_deals_match_tenant_membership(self):
        dispatcher = CustomUser.objects.create_user(username="dispatch-html", email="dispatch-html@test.uz", email_verified=True)
        org = Organization.objects.create(name="Tenant", inn="audit-100", owner=self.owner)
        load = Load.objects.create(owner=self.owner, organization=org, origin="A", destination="B", weight_kg=10,
                                   price=10, pickup_date=timezone.localdate(), expires_at=timezone.now() + timedelta(days=1))
        deal = Deal.objects.create(load=load, customer=self.owner, carrier=self.owner, agreed_price=10)
        self.client.force_login(dispatcher)
        self.assertEqual(list(self.client.get("/deals/").context["deals"]), [])
        OrganizationMember.objects.create(user=dispatcher, organization=org, role="dispatcher")
        self.assertEqual(list(self.client.get("/deals/").context["deals"]), [deal])


class ChatRobustnessTests(TransactionTestCase):
    def setUp(self):
        self.user = CustomUser.objects.create_user(username="chat", email="chat@test.uz", email_verified=True)
        load = Load.objects.create(owner=self.user, origin="A", destination="B", weight_kg=10, price=10,
                                   pickup_date=timezone.localdate(), expires_at=timezone.now() + timedelta(days=1))
        deal = Deal.objects.create(load=load, customer=self.user, carrier=self.user, agreed_price=10)
        self.conversation = Conversation.objects.create(deal=deal)
        self.conversation.participants.add(self.user)

    def communicator(self):
        socket = WebsocketCommunicator(ChatConsumer.as_asgi(), "/ws/messages/")
        socket.scope.update(user=self.user, url_route={"kwargs": {"conversation_id": self.conversation.pk}})
        return socket

    async def test_malformed_json_does_not_crash_chat(self):
        socket = self.communicator()
        connected, _ = await socket.connect()
        self.assertTrue(connected)
        await socket.send_to(text_data="{broken")
        self.assertEqual((await socket.receive_json_from())["type"], "error")
        await socket.send_json_to({"body": "Salom"})
        self.assertEqual((await socket.receive_json_from())["body"], "Salom")
        await socket.disconnect()

    async def test_revoked_verification_closes_existing_socket(self):
        socket = self.communicator()
        self.assertTrue((await socket.connect())[0])
        await database_sync_to_async(CustomUser.objects.filter(pk=self.user.pk).update)(email_verified=False)
        await socket.send_json_to({"body": "Salom"})
        self.assertEqual((await socket.receive_output())["code"], 4403)
        await socket.disconnect()

    async def test_oversized_frame_closes_socket(self):
        socket = self.communicator()
        self.assertTrue((await socket.connect())[0])
        await socket.send_to(text_data="x" * 32_001)
        self.assertEqual((await socket.receive_output())["code"], 1009)
        await socket.disconnect()


class SearchRobustnessTests(SimpleTestCase):
    def test_huge_numeric_query_is_validation_error(self):
        with self.assertRaises(ValueError):
            parse_query("9" * 400 + " ton")
        self.assertEqual(parse_query("Toshkent 1,5 ton")["min_weight"], 1500)


class ProductionConfigurationTests(SimpleTestCase):
    def import_settings(self, **overrides):
        env = os.environ | {
            "DJANGO_SETTINGS_MODULE": "config.settings.production", "DJANGO_SECRET_KEY": "test-" + "aB7q9W" * 12,
            "DATABASE_URL": "postgres://user:password@localhost/app?sslmode=require",
            "REDIS_URL": "redis://localhost:6379/0", "DJANGO_ALLOWED_HOSTS": "example.test",
            "CSRF_TRUSTED_ORIGINS": "https://example.test", "EMAIL_HOST": "smtp.example.test",
            "DEFAULT_FROM_EMAIL": "noreply@example.test", "EMAIL_USE_TLS": "True", "EMAIL_USE_SSL": "False",
        } | overrides
        script = ("from config.settings.production import *; "
                  "print(DATABASES['default']['OPTIONS']); print(EMAIL_USE_SSL, EMAIL_USE_TLS)")
        return subprocess.run([sys.executable, "-c", script], check=False,
                              env=env, capture_output=True, text=True, timeout=15)

    def test_database_tls_options_survive_production_configuration(self):
        result = self.import_settings()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("'sslmode': 'require'", result.stdout)

    def test_smtp_ssl_and_tls_are_mutually_exclusive(self):
        self.assertNotEqual(self.import_settings(EMAIL_USE_SSL="True").returncode, 0)
        result = self.import_settings(EMAIL_USE_SSL="True", EMAIL_USE_TLS="False")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("True False", result.stdout)

    def test_wildcard_and_subdomain_wildcard_hosts_are_rejected(self):
        for host in ("*", "*.example.test", ".example.test", "https://example.test"):
            with self.subTest(host=host):
                self.assertNotEqual(self.import_settings(DJANGO_ALLOWED_HOSTS=host).returncode, 0)

    def test_short_secret_is_rejected(self):
        self.assertNotEqual(self.import_settings(DJANGO_SECRET_KEY="short").returncode, 0)


class SearchLimitTests(TestCase):
    def test_search_limit_prevents_database_log_growth(self):
        user = CustomUser.objects.create_user(username="search-limit", email="search-limit@test.uz", email_verified=True)
        self.client.force_login(user)
        with patch("apps.ai_dispatcher.views.allow", return_value=False):
            self.assertEqual(self.client.post("/ai-dispatcher/", {"query": "Toshkent"}).status_code, 429)
        self.assertFalse(user.aiquerylog_set.exists())
