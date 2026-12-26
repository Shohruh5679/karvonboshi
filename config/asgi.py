import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")
from channels.auth import AuthMiddlewareStack
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.security.websocket import AllowedHostsOriginValidator
from django.core.asgi import get_asgi_application
from django.urls import path

django_application = get_asgi_application()

from apps.messaging.consumers import ChatConsumer

application = ProtocolTypeRouter(
    {
        "http": django_application,
        "websocket": AllowedHostsOriginValidator(
            AuthMiddlewareStack(
                URLRouter([path("ws/messages/<uuid:conversation_id>/", ChatConsumer.as_asgi())])
            )
        ),
    }
)
