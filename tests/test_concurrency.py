from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

from django.db import close_old_connections
from django.test import TransactionTestCase, skipUnlessDBFeature
from django.utils import timezone

from apps.accounts.models import CustomUser
from apps.accounts.tokens import issue_tokens, rotate_tokens
from apps.deals.models import Deal, Offer
from apps.deals.services import accept_offer
from apps.marketplace.models import Load


@skipUnlessDBFeature("has_select_for_update")
class PostgreSQLConcurrencyTests(TransactionTestCase):
    def setUp(self):
        self.owner = CustomUser.objects.create_user(username="owner", email="owner@test.uz")
        self.load = Load.objects.create(owner=self.owner, origin="A", destination="B", weight_kg=100,
            price=100, pickup_date=timezone.localdate(), expires_at=timezone.now()+timedelta(days=1))

    def test_competing_offers_have_exactly_one_winner(self):
        offers = [Offer.objects.create(load=self.load, proposer=self.owner, amount=100) for _ in range(2)]
        barrier = Barrier(2)

        def compete(pk):
            close_old_connections()
            try:
                offer = Offer.objects.get(pk=pk)
                actor = CustomUser.objects.get(pk=self.owner.pk)
                barrier.wait(timeout=10)
                try:
                    accept_offer(offer=offer, actor=actor)
                except ValueError:
                    return "rejected"
                return "accepted"
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(compete, [o.pk for o in offers]))
        self.assertCountEqual(results, ["accepted", "rejected"])
        self.assertEqual(Deal.objects.filter(load=self.load).count(), 1)

    def test_refresh_token_can_be_consumed_once(self):
        _, refresh = issue_tokens(self.owner)
        barrier = Barrier(2)

        def compete(_):
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                return rotate_tokens(refresh) is not None
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(compete, range(2)))
        self.assertCountEqual(results, [True, False])
