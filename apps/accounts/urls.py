from django.urls import path

from . import views

app_name = "accounts"
urlpatterns = [
    path("login/", views.UzbekLoginView.as_view(), name="login"),
    path("logout/", views.UzbekLogoutView.as_view(), name="logout"),
    path("signup/", views.signup, name="signup"),
    path("verify/<str:token>/", views.verify_email, name="verify-email"),
    path("invites/<str:token>/", views.accept_staff_invite, name="accept-staff-invite"),
]
