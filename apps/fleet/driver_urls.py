from django.urls import path

from .views import driver_home

app_name = "driver"
urlpatterns = [path("", driver_home, name="home")]
