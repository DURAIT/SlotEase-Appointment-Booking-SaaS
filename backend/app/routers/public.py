from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import slots as slot_math
from app.booking import create_booking
from app.config import get_settings
from app.database import get_db
from app.errors import APIError, SLOT_TAKEN_MESSAGE
from app.models import Appointment, Business, Service, User, WorkingHour
from app.notifications import deliver_confirmation, payment_url
from app.present import present_appointment
from app.schemas import BookIn, BookOut, ErrorOut, PublicBusinessOut, ServiceOut, SlotsOut
from app.utils import confirmation_message

router = APIRouter(prefix="/public", tags=["public"])


def _business_by_slug(db: Session, slug: str) -> Business:
    business = db.scalar(select(Business).where(Business.slug == slug))
    if business is None:
        raise APIError(404, "NOT_FOUND", "No business with that link.")
    return business


@router.get("/{slug}", response_model=PublicBusinessOut)
def public_business(slug: str, db: Session = Depends(get_db)) -> dict:
    business = _business_by_slug(db, slug)
    return {
        "name": business.name,
        "slug": business.slug,
        "phone": business.phone,
        "timezone": get_settings().timezone,
    }


@router.get("/{slug}/services", response_model=list[ServiceOut])
def public_services(slug: str, db: Session = Depends(get_db)) -> list[Service]:
    business = _business_by_slug(db, slug)
    return list(
        db.scalars(select(Service).where(Service.business_id == business.id).order_by(Service.id)).all()
    )


@router.get("/{slug}/slots", response_model=SlotsOut)
def public_slots(
    slug: str,
    service_id: int,
    slot_date: date = Query(alias="date"),
    db: Session = Depends(get_db),
) -> dict:
    business = _business_by_slug(db, slug)
    service = db.scalar(
        select(Service).where(Service.id == service_id, Service.business_id == business.id)
    )
    if service is None:
        raise APIError(404, "NOT_FOUND", "Service not found.")

    zone = slot_math.business_zone()
    hours = db.scalar(
        select(WorkingHour).where(
            WorkingHour.business_id == business.id,
            WorkingHour.weekday == slot_date.weekday(),
        )
    )
    window_start, window_end = slot_math.day_window(slot_date, zone)
    appointments = list(
        db.scalars(
            select(Appointment).where(
                Appointment.business_id == business.id,
                Appointment.start_time < window_end,
                Appointment.end_time > window_start,
            )
        ).all()
    )
    built = slot_math.build_slots(
        slot_date,
        hours,
        service.duration_min,
        appointments,
        now=slot_math.current_time(zone),
        zone=zone,
    )
    return {
        "date": slot_date.isoformat(),
        "service_id": service.id,
        "slots": [{"start": slot.start, "label": slot.label} for slot in built if slot.free],
    }


def _book(slug: str, body: BookIn, db: Session) -> dict:
    business = _business_by_slug(db, slug)
    try:
        appointment = create_booking(
            db,
            business,
            body.service_id,
            body.start,
            body.customer_name,
            body.customer_phone,
        )
        db.commit()
    except APIError:
        db.rollback()
        raise
    except IntegrityError:
        db.rollback()
        raise APIError(409, "SLOT_TAKEN", SLOT_TAKEN_MESSAGE) from None

    db.refresh(appointment)
    start_local = appointment.start_time.astimezone(slot_math.business_zone())
    message = confirmation_message(business.name, appointment.service.name, start_local)
    owner = db.scalar(select(User).where(User.business_id == business.id).order_by(User.id))
    link = deliver_confirmation(
        owner_email=owner.email if owner else None,
        business_name=business.name,
        business_phone=business.phone,
        customer_message=message,
        customer_name=appointment.customer.name,
        customer_phone=appointment.customer.phone,
    )
    return {
        "booking_id": appointment.id,
        "message": message,
        "whatsapp_url": link,
        "payment_url": payment_url(appointment.id),
        "appointment": present_appointment(appointment),
    }


@router.post(
    "/{slug}/book",
    response_model=BookOut,
    status_code=201,
    responses={409: {"model": ErrorOut}, 400: {"model": ErrorOut}},
)
@router.post("/{slug}/bookings", response_model=BookOut, status_code=201, include_in_schema=False)
def public_book(slug: str, body: BookIn, db: Session = Depends(get_db)) -> dict:
    return _book(slug, body, db)
