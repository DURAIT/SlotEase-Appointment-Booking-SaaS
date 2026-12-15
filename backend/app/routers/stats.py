from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import slots as slot_math
from app.database import get_db
from app.deps import get_current_user
from app.errors import APIError
from app.models import Appointment, User
from app.schemas import StatsOut

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("", response_model=StatsOut)
def stats(
    from_date: date | None = Query(default=None, alias="from"),
    to_date: date | None = Query(default=None, alias="to"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    zone = slot_math.business_zone()
    today = slot_math.current_time(zone).date()
    start_day = from_date or today
    end_day = to_date or start_day
    if end_day < start_day:
        raise APIError(400, "BAD_RANGE", "The end date is before the start date.")

    window_start, _ = slot_math.day_window(start_day, zone)
    _, window_end = slot_math.day_window(end_day, zone)
    rows = list(
        db.scalars(
            select(Appointment).where(
                Appointment.business_id == user.business_id,
                Appointment.start_time >= window_start,
                Appointment.start_time < window_end,
            )
        ).all()
    )
    cancelled = [row for row in rows if row.status == "cancelled"]
    active = [row for row in rows if row.status != "cancelled"]
    no_shows = [row for row in rows if row.status == "no_show"]
    completed = [row for row in rows if row.status == "completed"]
    booked = [row for row in rows if row.status == "booked"]
    # Estimated takings if booked and completed visits pay. No-shows and cancellations are left out.
    revenue = sum(row.service.price for row in rows if row.status in {"booked", "completed"})
    rate = (len(no_shows) / len(active)) if active else 0.0
    return {
        "from": start_day.isoformat(),
        "to": end_day.isoformat(),
        "bookings": len(active),
        "booked": len(booked),
        "completed": len(completed),
        "no_shows": len(no_shows),
        "cancelled": len(cancelled),
        "no_show_rate": round(rate, 4),
        "estimated_revenue": revenue,
    }
