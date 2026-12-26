from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.audit.services import record
from apps.marketplace.models import Load
from apps.organizations.services import can_manage_org, is_platform_admin, managed_organizations

from .models import Deal, Offer

TRANSITIONS = {
    Deal.Status.PENDING: {Deal.Status.ACCEPTED, Deal.Status.CANCELLED},
    Deal.Status.ACCEPTED: {Deal.Status.ASSIGNED, Deal.Status.CANCELLED},
    Deal.Status.ASSIGNED: {Deal.Status.IN_TRANSIT, Deal.Status.CANCELLED},
    Deal.Status.IN_TRANSIT: {Deal.Status.DELIVERED, Deal.Status.CANCELLED},
    Deal.Status.DELIVERED: set(),
    Deal.Status.CANCELLED: set(),
}


@transaction.atomic
def accept_offer(*, offer, actor, request=None):
    # Serialize all competing offers using the same parent row first.
    load = Load.objects.select_for_update().get(pk=offer.load_id)
    offer = Offer.objects.select_for_update().get(pk=offer.pk, load=load)
    offer.load = load
    if offer.load.owner_id != actor.id:
        raise PermissionError("Faqat yuk egasi taklifni qabul qiladi")
    if offer.amount <= 0 or offer.currency != load.currency:
        raise ValueError("Taklif summasi yoki valyutasi noto'g'ri")
    if (offer.status != "pending" or load.status != Load.Status.OPEN
            or load.expires_at <= timezone.now() or Deal.objects.filter(load=load).exists()):
        raise ValueError("Taklif endi faol emas")
    offer.status = "accepted"
    offer.save(update_fields=["status", "updated_at"])
    offer.load.status = Load.Status.BOOKED
    offer.load.save(update_fields=["status", "updated_at"])
    deal = Deal.objects.create(
        load=offer.load,
        customer=offer.load.owner,
        carrier=offer.proposer,
        offer=offer,
        agreed_price=offer.amount,
        currency=offer.currency,
    )
    record(actor=actor, action="offer_accepted", obj=deal, organization=offer.load.organization, request=request)
    return deal


@transaction.atomic
def transition_deal(*, deal, target, actor, request=None):
    deal = Deal.objects.select_for_update().get(pk=deal.pk)
    if not isinstance(target, str) or target not in TRANSITIONS.get(deal.status, set()):
        raise ValueError("Ruxsat etilmagan status o'zgarishi")
    if actor.id not in {deal.customer_id, deal.carrier_id, deal.driver_id} and not can_manage_org(actor, deal.load.organization_id):
        raise PermissionError("Ruxsat yo'q")
    if actor.role == "driver" and (
        actor.id != deal.driver_id or target not in {Deal.Status.IN_TRANSIT, Deal.Status.DELIVERED}
    ):
        raise PermissionError("Haydovchi bu amalni bajara olmaydi")
    deal.status = target
    deal.save(update_fields=["status", "updated_at"])
    record(
        actor=actor,
        action="deal_status_changed",
        obj=deal,
        organization=deal.load.organization,
        request=request,
        metadata={"status": target},
    )
    return deal


def visible_deals(user):
    if not user.is_authenticated or not user.is_active:
        return Deal.objects.none()
    if is_platform_admin(user):
        return Deal.objects.all()
    return Deal.objects.filter(
        Q(customer=user) | Q(carrier=user) | Q(driver=user)
        | Q(load__organization__in=managed_organizations(user))
    ).distinct()
