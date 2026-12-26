import hmac

from django.conf import settings
from django.http import HttpResponseForbidden, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST


@csrf_exempt
@require_POST
def webhook(request):
    supplied = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
    expected = settings.TELEGRAM_WEBHOOK_SECRET
    if not expected or not hmac.compare_digest(supplied, expected):
        return HttpResponseForbidden("Yaroqsiz webhook siri")
    return JsonResponse({"ok": True})


def home(request):
    from django.shortcuts import render

    return render(request, "telegram/home.html")
