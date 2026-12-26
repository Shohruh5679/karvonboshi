from django.urls import path

from .views import fleet_home

urlpatterns = [path("", fleet_home, name="fleet-home")]
