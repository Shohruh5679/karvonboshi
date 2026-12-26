from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.deals.api import DealViewSet
from apps.marketplace.api import LoadViewSet, TruckAvailabilityViewSet, transport_types

router = DefaultRouter()
router.register("loads", LoadViewSet, basename="load")
router.register("trucks", TruckAvailabilityViewSet, basename="truck")
router.register("deals", DealViewSet, basename="deal")
urlpatterns = [path("transport-types/", transport_types, name="transport-types"), path("", include(router.urls))]
