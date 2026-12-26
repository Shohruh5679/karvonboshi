from datetime import timedelta
from unittest.mock import patch

from django.db import OperationalError
from django.test import SimpleTestCase
from django.utils import timezone

from apps.deals.models import Deal, Offer
from apps.deals.services import accept_offer, transition_deal
from tests.test_security import SecurityBoundaryTests


class TransactionSafetyTests(SecurityBoundaryTests):
    def test_stale_offer_cannot_book_twice(self):
        offer = Offer.objects.create(load=self.load, proposer=self.driver, amount=100)
        stale = Offer.objects.get(pk=offer.pk)
        accept_offer(offer=offer, actor=self.customer)
        with self.assertRaises(ValueError):
            accept_offer(offer=stale, actor=self.customer)
        self.assertEqual(Deal.objects.filter(load=self.load).count(), 1)

    def test_expired_load_cannot_be_booked(self):
        self.load.expires_at = timezone.now() - timedelta(seconds=1)
        self.load.save()
        offer = Offer.objects.create(load=self.load, proposer=self.driver, amount=100)
        with self.assertRaises(ValueError):
            accept_offer(offer=offer, actor=self.customer)
        offer.refresh_from_db()
        self.assertEqual(offer.status, "pending")

    def test_stale_deal_cannot_overwrite_terminal_status(self):
        offer = Offer.objects.create(load=self.load, proposer=self.driver, amount=100)
        deal = accept_offer(offer=offer, actor=self.customer)
        transition_deal(deal=deal, target=Deal.Status.CANCELLED, actor=self.customer)
        with self.assertRaises(ValueError):
            transition_deal(deal=deal, target=Deal.Status.ACCEPTED, actor=self.customer)


class HealthTests(SimpleTestCase):
    def test_liveness_does_not_need_database(self):
        self.assertEqual(self.client.get("/health/live/").status_code, 200)

    def test_readiness_hides_dependency_error(self):
        with patch("apps.common.health.connection") as database:
            database.cursor.side_effect = OperationalError("secret")
            response = self.client.get("/health/ready/")
        self.assertEqual(response.status_code, 503)
        self.assertNotIn(b"secret", response.content)
