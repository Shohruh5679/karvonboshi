from decimal import Decimal

from .models import Match


def calculate_score(load, truck):
    reasons = []
    score = Decimal(0)
    if load.origin.casefold() == truck.origin.casefold():
        score += 30
        reasons.append("Jo'nash nuqtasi mos")
    if not truck.destination or load.destination.casefold() == truck.destination.casefold():
        score += 20
        reasons.append("Yo'nalish mos")
    if truck.capacity_kg >= load.weight_kg:
        score += 20
        reasons.append("Yuk sig'imi yetarli")
    if truck.body_type == load.body_type:
        score += 15
        reasons.append("Kuzov turi mos")
    if truck.available_date <= load.pickup_date:
        score += 15
        reasons.append("Sana mos")
    return min(score, Decimal(100)), reasons


def build_match(load, truck):
    score, reasons = calculate_score(load, truck)
    return Match.objects.update_or_create(load=load, truck=truck, defaults={"score": score, "reasons": reasons})[0]
