from django.urls import path

from .views import deals_home

urlpatterns = [path("", deals_home, name="deals-home")]
