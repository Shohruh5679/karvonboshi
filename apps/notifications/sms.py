import requests
from django.conf import settings


class SMSDeliveryError(Exception):
    pass


def send_otp(phone, code):
    if not settings.ESKIZ_API_TOKEN:
        raise SMSDeliveryError("SMS provider is not configured")
    try:
        response = requests.post(
            "https://notify.eskiz.uz/api/message/sms/send",
            headers={"Authorization": f"Bearer {settings.ESKIZ_API_TOKEN}"},
            data={"mobile_phone": phone.lstrip("+"), "message": settings.OTP_SMS_TEMPLATE.format(code=code),
                  "from": settings.ESKIZ_SENDER},
            timeout=(3, 10), allow_redirects=False,
        )
        if response.status_code != 200 or response.json().get("status") not in {"waiting", "success"}:
            raise SMSDeliveryError("SMS provider rejected request")
    except (requests.RequestException, ValueError) as exc:
        raise SMSDeliveryError("SMS provider unavailable") from exc
