from django.shortcuts import render

from apps.common.decorators import verified_user_required

from .models import Vehicle


@verified_user_required
def fleet_home(request):
    vehicles = Vehicle.objects.filter(organization__owner=request.user) | Vehicle.objects.filter(
        organization__members__user=request.user
    )
    return render(request, "fleet/home.html", {"vehicles": vehicles.distinct()})


@verified_user_required
def driver_home(request):
    if request.user.role != "driver":
        return render(request, "403.html", status=403)
    return render(
        request, "fleet/driver_home.html", {"deals": request.user.assigned_deals.select_related("load", "vehicle")}
    )
