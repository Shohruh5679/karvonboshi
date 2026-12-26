import re
from decimal import Decimal

from apps.audit.services import record
from apps.marketplace.services import visible_loads

from .models import AIQueryLog


def parse_query(text):
    if len(text) > 500 or re.search(r"ignore previous|system prompt|<script", text, re.IGNORECASE):
        raise ValueError("So'rov xavfsizlik qoidalariga mos emas.")
    cities = re.findall(r"([A-Z][a-zA-Z'ʻ’]+(?:kent|xoro|qand|on|iz|chi|bek|ye|ang|ar)?)", text)
    weight = re.search(r"(\d+(?:[.,]\d+)?)\s*ton", text, re.IGNORECASE)
    min_weight = None
    if weight:
        tonnes = Decimal(weight.group(1).replace(",", "."))
        if tonnes <= 0 or tonnes > 1000:
            raise ValueError("Og'irlik 0 dan katta va 1000 tonnagacha bo'lishi kerak.")
        min_weight = int(tonnes * 1000)
    return {
        "origin": cities[0] if cities else "",
        "destination": cities[1] if len(cities) > 1 else "",
        "min_weight": min_weight,
    }


def search(*, user, query, request=None):
    filters = parse_query(query)
    qs = visible_loads()
    if filters["origin"]:
        qs = qs.filter(origin__icontains=filters["origin"])
    if filters["destination"]:
        qs = qs.filter(destination__icontains=filters["destination"])
    if filters["min_weight"]:
        qs = qs.filter(weight_kg__gte=filters["min_weight"])
    log = AIQueryLog.objects.create(
        user=user, query=query, filters=filters, response_summary="Deterministik qidiruv ishlatildi"
    )
    record(actor=user, action="ai_search", obj=log, request=request)
    return qs[:20], filters
