from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.errors import APIError
from app.models import User, WorkingHour
from app.present import present_hours
from app.schemas import HoursOut, WorkingHoursPut

router = APIRouter(prefix="/working-hours", tags=["working hours"])


def _hours_for(db: Session, business_id: int) -> list[dict]:
    rows = db.scalars(
        select(WorkingHour)
        .where(WorkingHour.business_id == business_id)
        .order_by(WorkingHour.weekday)
    ).all()
    return [present_hours(row) for row in rows]


@router.get("", response_model=HoursOut)
def get_hours(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    return {"hours": _hours_for(db, user.business_id)}


@router.put("", response_model=HoursOut)
def put_hours(
    body: WorkingHoursPut,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    weekdays = [row.weekday for row in body.hours]
    if len(weekdays) != len(set(weekdays)):
        raise APIError(400, "DUPLICATE_DAY", "Each weekday can only be listed once.")

    existing = db.scalars(select(WorkingHour).where(WorkingHour.business_id == user.business_id)).all()
    for row in existing:
        db.delete(row)
    db.flush()
    for row in body.hours:
        db.add(
            WorkingHour(
                business_id=user.business_id,
                weekday=row.weekday,
                open_time=row.open_time,
                close_time=row.close_time,
            )
        )
    db.commit()
    return {"hours": _hours_for(db, user.business_id)}
