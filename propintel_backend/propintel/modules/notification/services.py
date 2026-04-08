"""
modules/notification/services.py

Notification module.

Registered actions
------------------
    notification.send_whatsapp  — send a WhatsApp message via Twilio
    notification.send_email     — send an email
    notification.send_sms       — send an SMS
"""
from __future__ import annotations
import logging
from router.dispatcher import dispatcher

logger = logging.getLogger("propintel.notification.services")


@dispatcher.register("notification", "send_whatsapp")
def handle_send_whatsapp(params: dict) -> dict:
    """
    Send a WhatsApp message via Twilio.
    Expected params: to (E.164 phone), message (str)
    """
    to      = params.get("to", "")
    message = params.get("message", "")

    if not to or not message:
        from core.exceptions import PropIntelBaseException
        raise PropIntelBaseException("'to' and 'message' are required for WhatsApp.")

    logger.info("notification.send_whatsapp: to=%s", to)

    try:
        from django.conf import settings
        from twilio.rest import Client

        account_sid = getattr(settings, "TWILIO_ACCOUNT_SID", None)
        auth_token  = getattr(settings, "TWILIO_AUTH_TOKEN", None)
        from_number = getattr(settings, "TWILIO_WHATSAPP_FROM", None)

        if not all([account_sid, auth_token, from_number]):
            raise EnvironmentError("Twilio credentials not configured in settings.")

        client = Client(account_sid, auth_token)
        msg = client.messages.create(
            body=message,
            from_=f"whatsapp:{from_number}",
            to=f"whatsapp:{to}",
        )
        return {"sent": True, "sid": msg.sid, "to": to}

    except ImportError:
        logger.warning("Twilio not installed. pip install twilio")
        return {"sent": False, "status": "twilio_not_installed"}
    except EnvironmentError as exc:
        return {"sent": False, "status": "config_missing", "detail": str(exc)}
    except Exception as exc:
        logger.exception("WhatsApp send failed: %s", exc)
        return {"sent": False, "status": "error", "detail": str(exc)}


@dispatcher.register("notification", "send_email")
def handle_send_email(params: dict) -> dict:
    """
    Send an email via Django's email backend.
    Expected params: to (str or list), subject (str), body (str)
    """
    to      = params.get("to")
    subject = params.get("subject", "(no subject)")
    body    = params.get("body", "")

    if not to:
        from core.exceptions import PropIntelBaseException
        raise PropIntelBaseException("'to' is required for send_email.")

    recipients = [to] if isinstance(to, str) else to

    logger.info("notification.send_email: to=%s subject=%s", recipients, subject)

    try:
        from django.core.mail import send_mail
        from django.conf import settings

        send_mail(
            subject=subject,
            message=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=recipients,
            fail_silently=False,
        )
        return {"sent": True, "to": recipients, "subject": subject}
    except Exception as exc:
        logger.exception("Email send failed: %s", exc)
        return {"sent": False, "detail": str(exc)}


@dispatcher.register("notification", "send_sms")
def handle_send_sms(params: dict) -> dict:
    """
    Send an SMS via Twilio.
    Expected params: to (E.164 phone), message (str)
    """
    logger.info("notification.send_sms: STUB called")
    # TODO: Implement similarly to send_whatsapp without the 'whatsapp:' prefix
    return {"status": "not_implemented"}
