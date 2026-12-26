from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import CustomUser
from apps.marketplace.models import Load, TruckAvailability
from apps.matching.services import calculate_score


class MatchingTests(TestCase):
    def test_matching_is_deterministic_and_explains_reasons(self):
        owner = CustomUser.objects.create_user(
            email="owner@example.test", username="owner", password="Strong-password-123"
        )
        load = Load.objects.create(
            owner=owner,
            slug="a-b-load",
            origin="Toshkent",
            destination="Buxoro",
            cargo_type="Umumiy",
            weight_kg=20000,
            body_type="tent",
            pickup_date=timezone.localdate(),
            price=1,
            expires_at=timezone.now() + timedelta(days=1),
        )
        truck = TruckAvailability.objects.create(
            owner=owner,
            slug="a-b-truck",
            origin="Toshkent",
            destination="Buxoro",
            available_date=timezone.localdate(),
            capacity_kg=22000,
            body_type="tent",
            load_type="full",
            expires_at=timezone.now() + timedelta(days=1),
        )
        score, reasons = calculate_score(load, truck)
        self.assertEqual(score, 100)
        self.assertGreaterEqual(len(reasons), 5)
