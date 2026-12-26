from django.shortcuts import render

from apps.common.decorators import verified_user_required

from .services import visible_deals


@verified_user_required
def deals_home(request):
    return render(
        request,
        "deals/home.html",
        {
            "deals": visible_deals(request.user).select_related("load").order_by("-created_at", "pk")
        },
    )
