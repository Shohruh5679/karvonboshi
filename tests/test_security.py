from datetime import timedelta
from tempfile import TemporaryDirectory

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.test.utils import override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import CustomUser
from apps.deals.models import Deal, Offer
from apps.deals.services import transition_deal
from apps.marketplace.models import Load
from apps.organizations.models import Organization
from apps.verification.models import PrivateDocument, VerificationRequest


class SecurityBoundaryTests(TestCase):
    def setUp(self):
        self.media_dir = TemporaryDirectory()
        self.media_override = override_settings(MEDIA_ROOT=self.media_dir.name)
        self.media_override.enable()
        self.customer = CustomUser.objects.create_user(
            email="customer@example.test", username="customer", password="Strong-password-123"
        )
        self.other = CustomUser.objects.create_user(
            email="other@example.test", username="other", password="Strong-password-123", email_verified=True
        )
        self.driver = CustomUser.objects.create_user(
            email="driver@example.test", username="driver", password="Strong-password-123", role="driver"
        )
        self.org = Organization.objects.create(name="Mijoz MCHJ", inn="309000001", owner=self.customer)
        self.load = Load.objects.create(
            owner=self.customer,
            organization=self.org,
            slug="toshkent-buxoro-xavfsiz",
            origin="Toshkent",
            destination="Buxoro",
            cargo_type="Umumiy",
            weight_kg=20000,
            body_type="tent",
            pickup_date=timezone.localdate(),
            price=5000000,
            expires_at=timezone.now() + timedelta(days=2),
        )

    def tearDown(self):
        self.media_override.disable()
        self.media_dir.cleanup()

    def test_user_cannot_read_other_users_load_through_api(self):
        client = APIClient()
        client.force_authenticate(self.other)
        response = client.get(f"/api/loads/{self.load.id}/")
        self.assertEqual(response.status_code, 403)

    def test_user_cannot_download_other_users_private_document(self):
        verification = VerificationRequest.objects.create(owner=self.customer, kind="driver")
        document = PrivateDocument.objects.create(
            request=verification,
            owner=self.customer,
            file=SimpleUploadedFile("guvohnoma.pdf", b"%PDF-1.4 test", content_type="application/pdf"),
            mime_type="application/pdf",
            size=13,
        )
        self.client.force_login(self.other)
        response = self.client.get(reverse("document-download", args=[document.id]))
        self.assertEqual(response.status_code, 404)
        # There is no public development MEDIA_URL shortcut for private files.
        public_attempt = self.client.get(document.file.url)
        self.assertEqual(public_attempt.status_code, 404)

    def test_driver_cannot_skip_deal_lifecycle(self):
        offer = Offer.objects.create(load=self.load, proposer=self.driver, amount=5000000)
        deal = Deal.objects.create(
            load=self.load,
            customer=self.customer,
            carrier=self.driver,
            driver=self.driver,
            offer=offer,
            agreed_price=5000000,
        )
        with self.assertRaises(ValueError):
            transition_deal(deal=deal, target=Deal.Status.DELIVERED, actor=self.driver)

    def test_customer_signup_cannot_choose_staff_role(self):
        response = self.client.post(
            reverse("accounts:signup"),
            {
                "email": "public@example.test",
                "username": "public",
                "phone": "+998900000000",
                "password1": "Very-long-password-123",
                "password2": "Very-long-password-123",
                "role": "admin",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(CustomUser.objects.get(email="public@example.test").role, CustomUser.Role.CUSTOMER)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_unverified_user_cannot_publish_a_load_via_api(self):
        client = APIClient()
        client.force_authenticate(self.customer)
        response = client.post(
            "/api/loads/",
            {
                "origin": "Toshkent",
                "destination": "Buxoro",
                "cargo_type": "Umumiy",
                "weight_kg": 5000,
                "body_type": "tent",
                "pickup_date": str(timezone.localdate()),
                "price": "1000000",
                "currency": "UZS",
                "payment_type": "bank",
                "expires_at": (timezone.now() + timedelta(days=1)).isoformat(),
            },
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_duplicate_route_loads_receive_unique_slugs(self):
        second = Load.objects.create(
            owner=self.customer,
            origin="Toshkent",
            destination="Buxoro",
            cargo_type="Umumiy",
            weight_kg=1000,
            body_type="tent",
            pickup_date=timezone.localdate(),
            price=1000000,
            expires_at=timezone.now() + timedelta(days=1),
        )
        self.assertNotEqual(self.load.slug, second.slug)
