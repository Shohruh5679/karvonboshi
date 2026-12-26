from datetime import timedelta

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import CustomUser
from apps.common.transport import TransportBodyType
from apps.marketplace.forms import LoadForm
from apps.marketplace.models import Load, TruckAvailability


class TransportTypeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = CustomUser.objects.create_user(
            email="transport@example.test", username="transport", email_verified=True,
        )
        cls.load = Load.objects.create(
            owner=cls.owner, origin="Toshkent", destination="Samarqand", cargo_type="Meva",
            weight_kg=1000, body_type="ref", pickup_date=timezone.localdate(), price=100000,
            expires_at=timezone.now() + timedelta(days=3),
        )
        cls.ref = cls.make_truck("ref")
        cls.tent = cls.make_truck("tent")
        cls.hidden = cls.make_truck("ref", active=False)

    @classmethod
    def make_truck(cls, body_type, **overrides):
        data = {
            "owner": cls.owner, "origin": "Toshkent", "destination": "Samarqand", "capacity_kg": 2000,
            "body_type": body_type, "available_date": timezone.localdate(), "load_type": "full",
            "expires_at": timezone.now() + timedelta(days=3),
        }
        data.update(overrides)
        return TruckAvailability.objects.create(**data)

    def test_catalog_is_public_and_read_only(self):
        response = self.client.get("/api/transport-types/")
        self.assertEqual(response.status_code, 200)
        entries = response.json()
        self.assertEqual(len(entries), len(TransportBodyType.choices))
        self.assertTrue(any(item["value"] == "ref" and item["label"] == "Refrijerator" for item in entries))
        self.assertEqual(self.client.post("/api/transport-types/", {}).status_code, 405)

    def test_load_form_offers_types_and_rejects_unknown_values(self):
        field = LoadForm().fields["body_type"]
        self.assertEqual(field.widget.input_type, "select")
        self.assertEqual(field.clean("ref"), "ref")
        with self.assertRaises(ValidationError):
            field.clean("unlisted-truck")

    def test_api_creates_valid_type_and_rejects_unknown_type(self):
        client = APIClient()
        client.force_authenticate(self.owner)
        data = {
            "origin": "Toshkent", "destination": "Buxoro", "cargo_type": "Uskuna", "weight_kg": 1000,
            "body_type": "lowbed", "pickup_date": timezone.localdate().isoformat(), "price": "100000",
            "expires_at": (timezone.now() + timedelta(days=3)).isoformat(),
        }
        response = client.post("/api/loads/", data, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["body_type"], "lowbed")
        self.assertEqual(response.data["body_type_display"], "Tral")
        data["body_type"] = "unlisted-truck"
        invalid = client.post("/api/loads/", data, format="json")
        self.assertEqual(invalid.status_code, 400)
        self.assertIn("body_type", invalid.data)

    def test_html_and_api_filters_return_only_selected_active_type(self):
        response = self.client.get("/trucks/", {"q": "Toshkent", "body_type": "ref"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual([truck.pk for truck in response.context["page_obj"]], [self.ref.pk])
        self.assertContains(response, "Refrijerator")
        self.assertContains(response, 'value="ref" selected')
        client = APIClient()
        result = client.get("/api/trucks/", {"body_type": "ref"})
        self.assertEqual(result.status_code, 200)
        self.assertEqual([item["id"] for item in result.data["results"]], [str(self.ref.pk)])
        self.assertEqual(result.data["results"][0]["body_type_display"], "Refrijerator")

    def test_load_filter_displays_name_and_preserves_selection(self):
        response = self.client.get("/loads/", {"body_type": "ref"})
        self.assertEqual(response.context["page_obj"].paginator.count, 1)
        self.assertContains(response, 'value="ref" selected')
        self.assertContains(response, "Refrijerator")
        self.assertEqual(self.client.get("/loads/", {"body_type": "tent"}).context["page_obj"].paginator.count, 0)

    def test_truck_pagination_keeps_route_and_type_filters(self):
        for _ in range(20):
            self.make_truck("ref")
        response = self.client.get("/trucks/", {"q": "Toshkent", "body_type": "ref", "page": "2"})
        page = response.context["page_obj"]
        self.assertEqual(page.number, 2)
        self.assertEqual(page.paginator.count, 21)
        self.assertEqual(len(page), 1)
        self.assertNotIn(self.hidden, list(page))
        self.assertContains(response, 'q=Toshkent&amp;body_type=ref&amp;page=1')
