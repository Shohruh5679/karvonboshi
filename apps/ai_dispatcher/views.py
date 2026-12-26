from django.shortcuts import render
from redis.exceptions import RedisError

from apps.common.decorators import verified_user_required
from apps.common.ratelimit import allow

from .services import search


@verified_user_required
def home(request):
    results = []
    error = None
    if request.method == "POST":
        try:
            if not allow(f"ai-search:{request.user.pk}", 20, 86400):
                return render(request, "ai_dispatcher/home.html",
                              {"results": [], "error": "Kunlik qidiruv limiti oshdi."}, status=429)
            results, _ = search(user=request.user, query=request.POST.get("query", ""), request=request)
        except (RedisError, OSError):
            return render(request, "ai_dispatcher/home.html",
                          {"results": [], "error": "Qidiruv vaqtincha mavjud emas."}, status=503)
        except ValueError as exc:
            error = str(exc)
    return render(request, "ai_dispatcher/home.html", {"results": results, "error": error})
