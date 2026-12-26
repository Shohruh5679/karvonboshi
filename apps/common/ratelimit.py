import threading

from django.conf import settings
from django.core.cache import cache
from django.http import JsonResponse
from django.utils.crypto import salted_hmac
from redis.exceptions import RedisError

_local_lock = threading.Lock()
_SCRIPT = """
local count = redis.call('INCR', KEYS[1])
if count == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end
return count
"""


def client_ip(request):
    if settings.TRUST_PROXY_HEADERS:
        return request.META.get("HTTP_X_FORWARDED_FOR", request.META.get("REMOTE_ADDR", "unknown")).split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "unknown")


def allow(key, limit, seconds):
    key = "limit:" + salted_hmac("rate-limit", key).hexdigest()
    if hasattr(cache, "client"):
        count = cache.client.get_client(write=True).eval(_SCRIPT, 1, key, seconds)
    else:
        # Local development only; production requires shared Redis.
        with _local_lock:
            cache.add(key, 0, seconds)
            count = cache.incr(key)
    return count <= limit


class AuthRateLimitMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method == "POST" and request.path.startswith(("/accounts/", "/api/auth/")):
            bucket = "refresh" if request.path.endswith("/refresh/") else "auth"
            try:
                allowed = allow(f"{bucket}:{client_ip(request)}", 60 if bucket == "refresh" else 20, 60)
            except (RedisError, OSError):
                return JsonResponse({"detail": "Xizmat vaqtincha mavjud emas"}, status=503)
            if not allowed:
                response = JsonResponse({"detail": "So'rovlar limiti oshdi"}, status=429)
                response["Retry-After"] = "60"
                return response
        return self.get_response(request)
