from datetime import datetime

from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import slots as slot_math
from app.errors import APIError, SLOT_TAKEN_MESSAGE
from app.models import Appointment, Business, Customer, Service, WorkingHour
from app.utils import normalize_phone


def create_booking(
    db: Session,
    business: Business,
    service_id: int,
    start: datetime,
    customer_name: str,
    customer_phone: str,
) -> Appointment:
    """Book one slot.

    The advisory lock is per business and is held until this transaction ends,
    so two overlapping bookings cannot both pass the free-slot check. The
    partial unique index on (business_id, start_time) is the backstop for the
    exact same start.
    """
    if start.tzinfo is None or start.tzinfo.utcoffset(start) is None:
        raise APIError(400, "SLOT_INVALID", "Start time must include a timezone.")

    zone = slot_math.business_zone()
    start_local = start.astimezone(zone)
    day = start_local.date()

    # One lock key per business. Concurrent books for this tenant queue here.
    db.execute(text("SELECT pg_advisory_xact_lock(CAST(:key AS bigint))"), {"key": business.id})

    service = db.scalar(
        select(Service).where(Service.id == service_id, Service.business_id == business.id)
    )
    if service is None:
        raise APIError(404, "NOT_FOUND", "Service not found.")

    hours = db.scalar(
        select(WorkingHour).where(
            WorkingHour.business_id == business.id,
            WorkingHour.weekday == day.weekday(),
        )
    )
    if hours is None:
        raise APIError(400, "SLOT_INVALID", "This business is closed that day.")

    window_start, window_end = slot_math.day_window(day, zone)
    appointments = list(
        db.scalars(
            select(Appointment).where(
                Appointment.business_id == business.id,
                Appointment.start_time < window_end,
                Appointment.end_time > window_start,
            )
        ).all()
    )
    now = slot_math.current_time(zone)
    open_slots = slot_math.build_slots(
        day,
        hours,
        service.duration_min,
        appointments,
        now=now,
        zone=zone,
    )
    chosen = next((slot for slot in open_slots if slot_math.same_instant(slot.start, start_local)), None)
    if chosen is None:
        raise APIError(400, "SLOT_INVALID", "That time is not a bookable slot.")
    if not chosen.free:
        raise APIError(409, "SLOT_TAKEN", SLOT_TAKEN_MESSAGE)

    phone = normalize_phone(customer_phone)
    name = customer_name.strip()
    customer = db.scalar(
        select(Customer).where(Customer.business_id == business.id, Customer.phone == phone)
    )
    if customer is None:
        customer = Customer(business_id=business.id, name=name, phone=phone)
        db.add(customer)
        db.flush()
    else:
        customer.name = name

    appointment = Appointment(
        business_id=business.id,
        service_id=service.id,
        customer_id=customer.id,
        start_time=chosen.start,
        end_time=chosen.end,
        status="booked",
    )
    db.add(appointment)
    try:
        db.flush()
    except IntegrityError as exc:
        raise APIError(409, "SLOT_TAKEN", SLOT_TAKEN_MESSAGE) from exc
    return appointment
