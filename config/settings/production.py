import sentry_sdk

from .base import *

DEBUG = False
TRUST_PROXY_HEADERS = True  # Web port is private; ingress must overwrite X-Forwarded-For.
if len(SECRET_KEY) < 50 or SECRET_KEY.startswith("development-only"):
    raise ImproperlyConfigured("Production requires a random DJANGO_SECRET_KEY of at least 50 characters.")
if not env("DATABASE_URL", default="") or DATABASES["default"]["ENGINE"] != "django.contrib.gis.db.backends.postgis":
    raise ImproperlyConfigured("Production requires an explicit PostgreSQL DATABASE_URL.")
if not env("REDIS_URL", default="") or not REDIS_URL.startswith(("redis://", "rediss://")):
    raise ImproperlyConfigured("Production requires an explicit Redis URL.")
DATABASES["default"]["CONN_MAX_AGE"] = 0  # ASGI: use an external pool when needed.
DATABASES["default"].setdefault("OPTIONS", {})["connect_timeout"] = 5
if not env("DJANGO_ALLOWED_HOSTS", default=""):
    raise RuntimeError("DJANGO_ALLOWED_HOSTS must be set in production.")
if not env("CSRF_TRUSTED_ORIGINS", default=""):
    raise RuntimeError("CSRF_TRUSTED_ORIGINS must be set in production.")
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[])
if any(not host or "*" in host or host.startswith(".") or "://" in host or "/" in host for host in ALLOWED_HOSTS) or any("*" in origin or not origin.startswith("https://") for origin in CSRF_TRUSTED_ORIGINS):
    raise ImproperlyConfigured("Explicit hosts and HTTPS CSRF origins are required.")
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = env("EMAIL_HOST")
EMAIL_PORT = env.int("EMAIL_PORT", default=587)
EMAIL_HOST_USER = env("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_SSL = env.bool("EMAIL_USE_SSL", default=False)
EMAIL_USE_TLS = env.bool("EMAIL_USE_TLS", default=not EMAIL_USE_SSL)
if EMAIL_USE_TLS and EMAIL_USE_SSL:
    raise ImproperlyConfigured("Choose either EMAIL_USE_TLS or EMAIL_USE_SSL, not both.")
EMAIL_TIMEOUT = 10
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL")
SECURE_REDIRECT_EXEMPT = [r"^health/live/$", r"^health/ready/$", r"^metrics$"]
ALLOWED_HOSTS = [*ALLOWED_HOSTS, "web"]  # Internal Prometheus scrape hostname.
SECURE_REFERRER_POLICY = "same-origin"
PRIVATE_S3_ENABLED = env.bool("PRIVATE_S3_ENABLED", default=False)
if PRIVATE_S3_ENABLED:
    STORAGES = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
        "private": {
            "BACKEND": "storages.backends.s3.S3Storage",
            "OPTIONS": {
                "bucket_name": env("AWS_STORAGE_BUCKET_NAME"),
                "endpoint_url": env("AWS_S3_ENDPOINT_URL", default=None),
                "region_name": env("AWS_S3_REGION_NAME", default="us-east-1"),
                "default_acl": None,
                "querystring_auth": True,
                "querystring_expire": 60,
                "file_overwrite": False,
                "object_parameters": {"CacheControl": "private, no-store"},
            },
        },
    }
CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": REDIS_URL,
        "OPTIONS": {"CLIENT_CLASS": "django_redis.client.DefaultClient", "SOCKET_CONNECT_TIMEOUT": 2, "SOCKET_TIMEOUT": 2},
    }
}
CHANNEL_LAYERS = {"default": {"BACKEND": "channels_redis.core.RedisChannelLayer", "CONFIG": {"hosts": [REDIS_URL]}}}
if env("SENTRY_DSN", default=""):
    sentry_sdk.init(dsn=env("SENTRY_DSN"), send_default_pii=False)
