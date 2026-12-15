from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from app.config import get_settings
from app.models import Appointment, WorkingHour
from app.utils import clock_label


def business_zone() -> ZoneInfo:
    return ZoneInfo(get_settings().timezone)


def current_time(zone: ZoneInfo | None = None) -> datetime:
    return datetime.now(zone or business_zone())


def day_window(day: date, zone: ZoneInfo | None = None) -> tuple[datetime, datetime]:
    tz = zone or business_zone()
    start = datetime.combine(day, time.min, tzinfo=tz)
    return start, start + timedelta(days=1)


@dataclass(frozen=True)
class Slot:
    start: datetime
    end: datetime
    free: bool

    @property
    def label(self) -> str:
        return clock_label(self.start)


def grid_for_hours(day: date, hours: WorkingHour, duration_min: int, zone: ZoneInfo) -> list[tuple[datetime, datetime]]:
    open_at = datetime.combine(day, hours.open_time, tzinfo=zone)
    close_at = datetime.combine(day, hours.close_time, tzinfo=zone)
    step = timedelta(minutes=duration_min)
    slots: list[tuple[datetime, datetime]] = []
    cursor = open_at
    while cursor + step <= close_at:
        slots.append((cursor, cursor + step))
        cursor += step
    return slots


def occupies(appointment: Appointment, start: datetime, end: datetime) -> bool:
    if appointment.status == "cancelled":
        return False
    return appointment.start_time < end and appointment.end_time > start


def build_slots(
    day: date,
    hours: WorkingHour | None,
    duration_min: int,
    appointments: list[Appointment],
    *,
    now: datetime,
    zone: ZoneInfo,
) -> list[Slot]:
    """Future grid points inside working hours. Booked times stay in the list with free=False."""
    if hours is None or duration_min <= 0:
        return []
    slots: list[Slot] = []
    for start, end in grid_for_hours(day, hours, duration_min, zone):
        if start <= now:
            continue
        busy = any(occupies(appointment, start, end) for appointment in appointments)
        slots.append(Slot(start=start, end=end, free=not busy))
    return slots


def same_instant(left: datetime, right: datetime) -> bool:
    return abs((left - right).total_seconds()) < 1
