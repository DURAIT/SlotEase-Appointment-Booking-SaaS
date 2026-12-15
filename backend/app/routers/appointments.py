from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import slots as slot_math
from app.database import get_db
from app.deps import get_current_user
from app.errors import APIError, SLOT_TAKEN_MESSAGE
from app.models import Appointment, User
from app.notifications import whatsapp_url
from app.present import present_appointment
from app.schemas import AppointmentOut, ReminderOut, StatusIn, WeekOut
from app.utils import clock_label

router = APIRouter(prefix="/appointments", tags=["appointments"])


def _on_day(db: Session, business_id: int, day: date) -> list[Appointment]:
    zone = slot_math.business_zone()
    start, end = slot_math.day_window(day, zone)
    return list(
        db.scalars(
            select(Appointment)
            .where(
                Appointment.business_id == business_id,
                Appointment.start_time >= start,
                Appointment.start_time < end,
            )
            .order_by(Appointment.start_time)
        ).all()
    )


@router.get("", response_model=list[AppointmentOut])
def list_appointments(
    slot_date: date | None = Query(default=None, alias="date"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    zone = slot_math.business_zone()
    day = slot_date or slot_math.current_time(zone).date()
    return [present_appointment(row) for row in _on_day(db, user.business_id, day)]


@router.get("/week", response_model=WeekOut)
def week_appointments(
    start: date | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    zone = slot_math.business_zone()
    today = slot_math.current_time(zone).date()
    first = start or (today - timedelta(days=today.weekday()))
    days = []
    for offset in range(7):
        day = first + timedelta(days=offset)
        days.append(
            {
                "date": day.isoformat(),
                "appointments": [present_appointment(row) for row in _on_day(db, user.business_id, day)],
            }
        )
    return {"start": first.isoformat(), "days": days}


@router.get("/reminders", response_model=list[ReminderOut])
def reminders(
    hours: int = Query(default=2, ge=1, le=48),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    """Stretch hook: bookings that start within the next N hours, with a WhatsApp reminder link."""
    zone = slot_math.business_zone()
    now = slot_math.current_time(zone)
    until = now + timedelta(hours=hours)
    rows = db.scalars(
        select(Appointment)
        .where(
            Appointment.business_id == user.business_id,
            Appointment.status == "booked",
            Appointment.start_time > now,
            Appointment.start_time <= until,
        )
        .order_by(Appointment.start_time)
    ).all()
    business = user.business
    payload = []
    for row in rows:
        start_local = row.start_time.astimezone(zone)
        text = (
            f"Hi {row.customer.name}, this is {business.name}. "
            f"Reminder: your {row.service.name} is at {clock_label(start_local)} today."
        )
        payload.append(
            {
                "appointment": present_appointment(row),
                "whatsapp_url": whatsapp_url(row.customer.phone, text),
                "message": text,
            }
        )
    return payload


@router.patch("/{appointment_id}", response_model=AppointmentOut)
def update_status(
    appointment_id: int,
    body: StatusIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    appointment = db.scalar(
        select(Appointment).where(
            Appointment.id == appointment_id,
            Appointment.business_id == user.business_id,
        )
    )
    if appointment is None:
        raise APIError(404, "NOT_FOUND", "Appointment not found.")
    appointment.status = body.status
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise APIError(409, "SLOT_TAKEN", SLOT_TAKEN_MESSAGE) from None
    db.refresh(appointment)
    return present_appointment(appointment)
