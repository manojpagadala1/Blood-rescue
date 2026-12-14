import base64
import os
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.mail import send_mail

from .models import NotificationLog


def send_notification(channel, recipient, message, request=None, donor_response=None):
    log = NotificationLog.objects.create(
        channel=channel,
        recipient=recipient,
        message=message,
        status="SKIPPED",
        request=request,
        donor_response=donor_response,
    )

    try:
        if channel == "EMAIL":
            send_mail(
                "BloodRescue AI notification",
                message,
                settings.DEFAULT_FROM_EMAIL,
                [recipient],
                fail_silently=False,
            )
        elif channel == "SMS":
            account_sid = os.getenv("TWILIO_ACCOUNT_SID")
            auth_token = os.getenv("TWILIO_AUTH_TOKEN")
            from_number = os.getenv("TWILIO_FROM_NUMBER")
            if not all((account_sid, auth_token, from_number)):
                log.error = "Twilio SMS settings are not configured."
                log.save(update_fields=["error"])
                return log
            credentials = base64.b64encode(f"{account_sid}:{auth_token}".encode()).decode()
            url = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Messages.json"
            body = urlencode({"To": recipient, "From": from_number, "Body": message}).encode()
            request_object = Request(
                url,
                data=body,
                headers={"Authorization": f"Basic {credentials}"},
                method="POST",
            )
            with urlopen(request_object, timeout=10) as response:
                response.read()
        else:
            log.error = "Unsupported notification channel."
            log.save(update_fields=["error"])
            return log
        log.status = "SENT"
        log.save(update_fields=["status"])
    except Exception as error:
        log.status = "FAILED"
        log.error = str(error)
        log.save(update_fields=["status", "error"])
    return log
