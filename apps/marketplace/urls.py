from django.urls import path

from . import views

app_name = "loads"
urlpatterns = [
    path("loads/", views.load_list, name="list"),
    path("loads/new/", views.load_create, name="create"),
    path("loads/<slug:slug>/", views.load_detail, name="detail"),
    path("trucks/", views.truck_list, name="truck-list"),
    path("trucks/<slug:slug>/", views.truck_detail, name="truck-detail"),
]
