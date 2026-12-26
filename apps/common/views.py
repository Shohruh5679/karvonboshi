from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views import View

from .decorators import verified_user_required
from .transport import transport_catalog


def home(request):
    return render(request, "home.html", {"transport_types": transport_catalog()[:6]})


@verified_user_required
def dashboard(request):
    if request.user.role == "driver":
        return redirect("driver:home")
    return render(request, "dashboard.html")


@verified_user_required
def settings_view(request):
    return render(request, "settings.html")


class HealthView(View):
    def get(self, request):
        return JsonResponse({"status": "ok", "service": "karvonboshi"})
