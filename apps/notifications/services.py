from .models import Notification, NotificationPreference


def notify(*, user, kind, title, body, payload=None):
    pref, _ = NotificationPreference.objects.get_or_create(user=user)
    if pref.in_app_enabled:
        return Notification.objects.create(user=user, kind=kind, title=title, body=body, payload=payload or {})
