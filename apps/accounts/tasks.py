from celery import shared_task
from cryptography.fernet import InvalidToken
from django.db import connection, transaction
from django.utils import timezone

from apps.notifications.outbox import cipher
from apps.notifications.sms import SMSDeliveryError, send_otp

from .models import PhoneChallenge


@shared_task(ignore_result=True)
def deliver_phone_challenges():
    # No automatic retry on ambiguous SMS provider timeouts, to bound paid SMS sends.
    for _ in range(50):
        with transaction.atomic():
            pending = PhoneChallenge.objects.filter(delivery_status="pending", consumed_at__isnull=True)
            pending = pending.select_for_update(skip_locked=True) if connection.features.has_select_for_update_skip_locked else pending.select_for_update()
            item = pending.order_by("created_at").first()
            if not item:
                return
            if item.expires_at <= timezone.now():
                item.delivery_status = "expired"
            else:
                try:
                    send_otp(item.phone, cipher().decrypt(item.encrypted_code.encode()).decode())
                except (SMSDeliveryError, InvalidToken):
                    item.delivery_status = "failed"
                else:
                    item.delivery_status = "sent"
            item.encrypted_code = ""
            item.save(update_fields=["delivery_status", "encrypted_code", "updated_at"])
