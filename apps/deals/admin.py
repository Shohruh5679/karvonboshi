from django.contrib import admin

from .models import Deal, Offer


@admin.register(Deal)
class DealAdmin(admin.ModelAdmin):
    list_display = ("load", "customer", "carrier", "driver", "status", "agreed_price", "created_at")
    list_filter = ("status", "currency")
    search_fields = ("load__origin", "load__destination", "customer__email", "carrier__email")
    readonly_fields = ("created_at", "updated_at")


@admin.register(Offer)
class OfferAdmin(admin.ModelAdmin):
    list_display = ("load", "proposer", "amount", "currency", "status", "created_at")
    list_filter = ("status", "currency")
