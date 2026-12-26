from django.contrib import admin
from django.urls import include, path

from apps.accounts import otp_views, token_views
from apps.common.health import live, ready
from apps.common.metrics import metrics
from apps.common.views import HealthView, dashboard, home, settings_view

urlpatterns = [
    path("metrics", metrics, name="metrics"),
    path("api/auth/phone/request/", otp_views.request_code),
    path("api/auth/phone/verify/", otp_views.verify_code),
    path("api/auth/csrf/", token_views.csrf),
    path("api/auth/login/", token_views.login),
    path("api/auth/refresh/", token_views.refresh),
    path("api/auth/logout/", token_views.logout),
    path("health/live/", live),
    path("health/ready/", ready),
    path("admin/", admin.site.urls),
    path("health/", HealthView.as_view(), name="health"),
    path("", home, name="home"),
    path("dashboard/", dashboard, name="dashboard"),
    path("settings/", settings_view, name="settings"),
    path("accounts/", include("apps.accounts.urls")),
    path("", include("apps.marketplace.urls")),
    path("fleet/", include("apps.fleet.urls")),
    path("driver/", include("apps.fleet.driver_urls")),
    path("deals/", include("apps.deals.urls")),
    path("messages/", include("apps.messaging.urls")),
    path("verification/", include("apps.verification.urls")),
    path("ai-dispatcher/", include("apps.ai_dispatcher.urls")),
    path("telegram/", include("apps.telegram.urls")),
    path("api/", include("config.api_urls")),
]
