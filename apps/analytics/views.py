from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import render

from apps.deals.services import visible_deals


@login_required
def dashboard(request):
    if request.user.role not in {"admin", "dispatcher"}:
        return HttpResponseForbidden("Ruxsat yo'q")
    return render(request, "analytics/dashboard.html", {"deals": visible_deals(request.user)})
