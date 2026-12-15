import logging
import smtplib
from email.message import EmailMessage
from urllib.parse import quote

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)


def whatsapp_url(phone: str, text: str) -> str:
    digits = "".join(character for character in phone if character.isdigit())
    return f"https://wa.me/{digits}?text={quote(text)}"


def payment_url(booking_id: int) -> str | None:
    base = get_settings().payment_link_base.strip()
    if not base:
        return None
    return f"{base.rstrip('/')}/{booking_id}"


def send_owner_email(to_email: str, subject: str, body: str) -> bool:
    settings = get_settings()
    if settings.resend_api_key:
        return _send_resend(to_email, subject, body)
    if settings.smtp_host:
        return _send_smtp(to_email, subject, body)
    logger.info("No email provider configured; confirmation email skipped")
    return False


def deliver_confirmation(
    *,
    owner_email: str | None,
    business_name: str,
    business_phone: str,
    customer_message: str,
    customer_name: str,
    customer_phone: str,
) -> str:
    """Email the owner when a provider is configured. Always return WhatsApp click-to-chat."""
    if owner_email:
        subject = f"New booking at {business_name}"
        body = (
            f"{customer_message}\n\n"
            f"Customer: {customer_name}\n"
            f"Phone: {customer_phone}\n"
        )
        try:
            send_owner_email(owner_email, subject, body)
        except Exception:
            logger.exception("Confirmation email failed")
    return whatsapp_url(business_phone, customer_message)


def _send_resend(to_email: str, subject: str, body: str) -> bool:
    settings = get_settings()
    response = httpx.post(
        "https://api.resend.com/emails",
        headers={"Authorization": f"Bearer {settings.resend_api_key}"},
        json={
            "from": settings.email_from,
            "to": [to_email],
            "subject": subject,
            "text": body,
        },
        timeout=10,
    )
    response.raise_for_status()
    return True


def _send_smtp(to_email: str, subject: str, body: str) -> bool:
    settings = get_settings()
    message = EmailMessage()
    message["From"] = settings.email_from
    message["To"] = to_email
    message["Subject"] = subject
    message.set_content(body)
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
        smtp.starttls()
        if settings.smtp_user:
            smtp.login(settings.smtp_user, settings.smtp_password)
        smtp.send_message(message)
    return True
