from django.urls import path

from . import views

urlpatterns = [path("", views.home, name="telegram-home"), path("webhook/", views.webhook, name="telegram-webhook")]
