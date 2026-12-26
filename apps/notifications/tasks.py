import json
from datetime import timedelta
from smtplib import SMTPException

from celery import shared_task
from cryptography.fernet import InvalidToken
from django.core.mail import send_mail
from django.db import connection, transaction
from django.utils import timezone

from .models import EmailOutbox
from .outbox import cipher


@shared_task(ignore_result=True)
def deliver_email_outbox(batch_size=50):
    delivered = 0
    for _ in range(min(batch_size, 100)):
        with transaction.atomic():
            pending = EmailOutbox.objects.filter(status="pending", available_at__lte=timezone.now())
            if connection.features.has_select_for_update_skip_locked:
                pending = pending.select_for_update(skip_locked=True)
            else:
                pending = pending.select_for_update()
            item = pending.order_by("available_at").first()
            if item is None:
                break
            item.attempts += 1
            try:
                payload = json.loads(cipher().decrypt(item.encrypted_payload.encode()))
                if send_mail(payload["subject"], payload["body"], None, [payload["recipient"]]) != 1:
                    raise SMTPException("Message not accepted")
            except (SMTPException, OSError, InvalidToken, ValueError) as exc:
                item.error_type = type(exc).__name__
                item.available_at = timezone.now() + timedelta(seconds=min(3600, 30 * 2 ** item.attempts))
                if item.attempts >= 8 or isinstance(exc, InvalidToken):
                    item.status = "failed"
            else:
                item.status = "sent"
                item.sent_at = timezone.now()
                item.encrypted_payload = ""
                item.error_type = ""
                delivered += 1
            item.save()
    return delivered
