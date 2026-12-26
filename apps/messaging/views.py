from django.db.models import Count
from django.shortcuts import render

from apps.common.decorators import verified_user_required

from .models import Conversation


@verified_user_required
def home(request):
    return render(
        request,
        "messaging/home.html",
        {"conversations": Conversation.objects.filter(participants=request.user)
         .select_related("deal__load").annotate(message_count=Count("messages"))
         .order_by("-created_at", "pk")},
    )
