from datetime import datetime, time
from typing import Literal

import email_validator
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.utils import normalize_phone


def _email(value: str) -> str:
    """Syntax only. Demo addresses use reserved domains and must work offline."""
    cleaned = value.strip().lower()
    try:
        parsed = email_validator.validate_email(cleaned, check_deliverability=False)
    except email_validator.EmailNotValidError as exc:
        raise ValueError(str(exc)) from None
    return parsed.normalized.lower()

AppointmentStatus = Literal["booked", "completed", "cancelled", "no_show"]


class RegisterIn(BaseModel):
    business_name: str = Field(min_length=2, max_length=200)
    slug: str = Field(min_length=2, max_length=80, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    phone: str
    email: str
    password: str = Field(min_length=8, max_length=72)

    @field_validator("password")
    @classmethod
    def password_fits_bcrypt(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password is too long.")
        return value

    @field_validator("business_name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Business name is too short.")
        return cleaned

    @field_validator("slug")
    @classmethod
    def clean_slug(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("email")
    @classmethod
    def clean_email(cls, value: str) -> str:
        return _email(value)

    @field_validator("phone")
    @classmethod
    def clean_phone(cls, value: str) -> str:
        return normalize_phone(value)


class LoginIn(BaseModel):
    email: str
    password: str = Field(min_length=1, max_length=64)

    @field_validator("email")
    @classmethod
    def clean_email(cls, value: str) -> str:
        return _email(value)


class UserOut(BaseModel):
    id: int
    email: str
    role: str


class BusinessOut(BaseModel):
    id: int
    name: str
    slug: str
    phone: str
    plan: str


class AuthOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
    business: BusinessOut
    timezone: str


class PublicBusinessOut(BaseModel):
    name: str
    slug: str
    phone: str
    timezone: str


class ServiceIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    duration_min: int = Field(ge=5, le=480)
    price: int = Field(ge=0, le=1_000_000)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Service name is required.")
        return cleaned


class ServicePatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    duration_min: int | None = Field(default=None, ge=5, le=480)
    price: int | None = Field(default=None, ge=0, le=1_000_000)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Service name is required.")
        return cleaned


class ServiceOut(BaseModel):
    id: int
    name: str
    duration_min: int
    price: int


class WorkingHourIn(BaseModel):
    weekday: int = Field(ge=0, le=6)
    open_time: time
    close_time: time

    @model_validator(mode="after")
    def close_after_open(self) -> "WorkingHourIn":
        if self.close_time <= self.open_time:
            raise ValueError("Close time must be after open time.")
        return self


class WorkingHoursPut(BaseModel):
    hours: list[WorkingHourIn]


class WorkingHourOut(BaseModel):
    weekday: int
    open_time: str
    close_time: str


class HoursOut(BaseModel):
    hours: list[WorkingHourOut]


class SlotOut(BaseModel):
    start: datetime
    label: str


class SlotsOut(BaseModel):
    date: str
    service_id: int
    slots: list[SlotOut]


class BookIn(BaseModel):
    service_id: int = Field(ge=1)
    start: datetime
    customer_name: str = Field(min_length=2, max_length=120)
    customer_phone: str

    @field_validator("start")
    @classmethod
    def timezone_required(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.tzinfo.utcoffset(value) is None:
            raise ValueError("start must include a timezone offset")
        return value

    @field_validator("customer_name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Name is too short.")
        return cleaned

    @field_validator("customer_phone")
    @classmethod
    def clean_phone(cls, value: str) -> str:
        return normalize_phone(value)


class AppointmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    service_id: int
    service_name: str
    duration_min: int
    price: int
    customer_name: str
    customer_phone: str
    start_time: datetime
    end_time: datetime
    status: AppointmentStatus


class BookOut(BaseModel):
    booking_id: int
    message: str
    whatsapp_url: str
    payment_url: str | None = None
    appointment: AppointmentOut


class StatusIn(BaseModel):
    status: AppointmentStatus


class DayOut(BaseModel):
    date: str
    appointments: list[AppointmentOut]


class WeekOut(BaseModel):
    start: str
    days: list[DayOut]


class StatsOut(BaseModel):
    from_date: str = Field(alias="from")
    to: str
    bookings: int
    booked: int
    completed: int
    no_shows: int
    cancelled: int
    no_show_rate: float
    estimated_revenue: int

    model_config = ConfigDict(populate_by_name=True)


class ReminderOut(BaseModel):
    appointment: AppointmentOut
    whatsapp_url: str
    message: str


class ErrorOut(BaseModel):
    code: str
    message: str
