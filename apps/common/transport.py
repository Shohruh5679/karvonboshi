"""Shared freight body types for listings, fleet, forms and APIs."""

from django.db import models


class TransportBodyType(models.TextChoices):
    TENT = "tent", "Tent"
    REFRIGERATOR = "ref", "Refrijerator"
    ISOTHERMAL = "isotherm", "Izotermik"
    FLATBED = "bortli", "Bortli"
    VAN = "van", "Furgon"
    DUMP = "dump", "Samosval"
    TANK = "tank", "Sisterna"
    CONTAINER = "container", "Konteyner tashuvchi"
    PLATFORM = "platform", "Platforma"
    LOWBED = "lowbed", "Tral"
    CAR_CARRIER = "car_carrier", "Avtovoz"
    OTHER = "other", "Boshqa"


TRANSPORT_DESCRIPTIONS = {
    "tent": "Tent bilan yopilgan yuklar uchun.",
    "ref": "Haroratni boshqarish talab etiladigan yuklar uchun.",
    "isotherm": "Issiqlikdan izolyatsiyalangan yopiq kuzov.",
    "bortli": "Yon bortli, tepadan ochiq yuklash uchun.",
    "van": "Yopiq, qattiq kuzovdagi yuk tashish uchun.",
    "dump": "Qum, shag‘al va boshqa sochiluvchan yuklar uchun.",
    "tank": "Suyuqlik tashishga mo‘ljallangan kuzov.",
    "container": "Yuk konteynerlarini tashish uchun.",
    "platform": "Ochiq platformada yuk tashish uchun.",
    "lowbed": "Og‘ir texnika uchun past platforma.",
    "car_carrier": "Avtomobillarni tashish uchun.",
    "other": "Ro‘yxatda bo‘lmagan maxsus kuzovlar.",
}


def transport_catalog():
    return [
        {"value": value, "label": label, "description": TRANSPORT_DESCRIPTIONS[value]}
        for value, label in TransportBodyType.choices
    ]
