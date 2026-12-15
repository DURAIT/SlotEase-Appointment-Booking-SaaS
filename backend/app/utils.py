import re
from datetime import datetime


def normalize_phone(raw: str) -> str:
    text = raw.strip()
    digits = re.sub(r"\D", "", text)
    if len(digits) < 8 or len(digits) > 15:
        raise ValueError("Enter a phone number with 8 to 15 digits.")
    if text.startswith("+"):
        return f"+{digits}"
    return digits


def clock_label(moment: datetime) -> str:
    hour = moment.strftime("%I").lstrip("0") or "12"
    return f"{hour}:{moment.strftime('%M %p')}"


def confirmation_message(business_name: str, service_name: str, start: datetime) -> str:
    when = f"{start.strftime('%a')} {start.day} {start.strftime('%b')}, {clock_label(start)}"
    return f"Your {service_name} is booked for {when}. We'll see you at {business_name}."
