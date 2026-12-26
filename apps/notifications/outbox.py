import base64
import hashlib
import json

from cryptography.fernet import Fernet
from django.conf import settings
from django.utils import timezone

from .models import EmailOutbox


def cipher():
    key = hashlib.sha256((settings.SECRET_KEY + ":email-outbox:v1").encode()).digest()
    return Fernet(base64.urlsafe_b64encode(key))


def enqueue_email(*, subject, body, recipient):
    payload = json.dumps({"subject": subject, "body": body, "recipient": recipient}).encode()
    return EmailOutbox.objects.create(
        encrypted_payload=cipher().encrypt(payload).decode(), available_at=timezone.now()
    )
