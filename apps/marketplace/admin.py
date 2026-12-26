from django.contrib import admin

from .models import Load, SavedSearch, TruckAvailability


@admin.register(Load)
class LoadAdmin(admin.ModelAdmin):
    list_display = (
        "origin",
        "destination",
        "owner",
        "organization",
        "weight_kg",
        "status",
        "pickup_date",
        "expires_at",
    )
    list_filter = ("status", "body_type", "currency")
    search_fields = ("origin", "destination", "owner__email")
    readonly_fields = ("created_at", "updated_at")


@admin.register(TruckAvailability)
class TruckAvailabilityAdmin(admin.ModelAdmin):
    list_display = ("origin", "destination", "owner", "capacity_kg", "body_type", "active", "available_date")
    list_filter = ("active", "body_type", "load_type")
    search_fields = ("origin", "destination", "owner__email")


admin.site.register(SavedSearch)
