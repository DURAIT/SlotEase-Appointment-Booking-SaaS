"""Demo tenants: Glow Salon and City Physio.

Safe to run more than once. If Glow Salon already exists, this does nothing.
"""

from datetime import date, datetime, time, timedelta

from sqlalchemy import select

from app.auth import hash_password
from app.database import Base, SessionLocal, engine
from app.models import Appointment, Business, Customer, Service, User, WorkingHour
from app.slots import business_zone

GLOW_EMAIL = "owner@glowsalon.example"
GLOW_PASSWORD = "GlowSalon123"
PHYSIO_EMAIL = "physio@cityphysio.example"
PHYSIO_PASSWORD = "CityPhysio123"


def _at(day: date, hour: int, minute: int) -> datetime:
    return datetime.combine(day, time(hour, minute), tzinfo=business_zone())


def seed() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        existing = db.scalar(select(Business).where(Business.slug == "glow-salon"))
        if existing is not None:
            return
        _create_glow(db)
        _create_physio(db)
        db.commit()
    finally:
        db.close()


def _add_hours(db, business_id: int, weekdays: range, open_at: str, close_at: str) -> None:
    open_time = time.fromisoformat(open_at)
    close_time = time.fromisoformat(close_at)
    for weekday in weekdays:
        db.add(
            WorkingHour(
                business_id=business_id,
                weekday=weekday,
                open_time=open_time,
                close_time=close_time,
            )
        )


def _create_glow(db) -> None:
    business = Business(
        name="Glow Salon",
        slug="glow-salon",
        phone="+919811100001",
        plan="starter",
    )
    db.add(business)
    db.flush()
    db.add(
        User(
            business_id=business.id,
            email=GLOW_EMAIL,
            password_hash=hash_password(GLOW_PASSWORD),
            role="owner",
        )
    )
    haircut = Service(business_id=business.id, name="Haircut", duration_min=45, price=500)
    beard = Service(business_id=business.id, name="Beard", duration_min=30, price=250)
    facial = Service(business_id=business.id, name="Facial", duration_min=45, price=800)
    spa = Service(business_id=business.id, name="Hair Spa", duration_min=60, price=1200)
    db.add_all([haircut, beard, facial, spa])
    db.flush()
    _add_hours(db, business.id, range(0, 6), "10:00", "19:00")

    today = datetime.now(business_zone()).date()
    people = [
        ("Priya S", "+919810000001"),
        ("Amit K", "+919810000002"),
        ("Neha R", "+919810000003"),
        ("Rohan M", "+919810000004"),
        ("Kavya P", "+919810000005"),
        ("Imran Q", "+919810000006"),
        ("Sana V", "+919810000007"),
        ("Dev L", "+919810000008"),
        ("Meera T", "+919810000009"),
        ("Arjun B", "+919810000010"),
        ("Pooja N", "+919810000011"),
        ("Rhea D", "+919810000012"),
    ]
    customers = []
    for name, phone in people:
        customer = Customer(business_id=business.id, name=name, phone=phone)
        db.add(customer)
        customers.append(customer)
    db.flush()

    by_name = {"Haircut": haircut, "Beard": beard, "Facial": facial, "Hair Spa": spa}
    # Twelve visits across the open day. Times do not overlap.
    book = [
        (0, "Haircut", 10, 0, "completed"),
        (1, "Beard", 10, 45, "booked"),
        (2, "Haircut", 11, 15, "booked"),
        (3, "Facial", 12, 0, "booked"),
        (4, "Beard", 12, 45, "completed"),
        (5, "Hair Spa", 13, 15, "booked"),
        (6, "Haircut", 14, 15, "no_show"),
        (7, "Beard", 15, 0, "booked"),
        (8, "Facial", 15, 30, "completed"),
        (9, "Haircut", 16, 15, "booked"),
        (10, "Beard", 17, 0, "booked"),
        (11, "Haircut", 17, 30, "booked"),
    ]
    for index, service_name, hour, minute, status in book:
        service = by_name[service_name]
        start = _at(today, hour, minute)
        db.add(
            Appointment(
                business_id=business.id,
                service_id=service.id,
                customer_id=customers[index].id,
                start_time=start,
                end_time=start + timedelta(minutes=service.duration_min),
                status=status,
            )
        )

    yesterday = today - timedelta(days=1)
    tomorrow = today + timedelta(days=1)
    extra_customer = Customer(business_id=business.id, name="Tara J", phone="+919810000013")
    db.add(extra_customer)
    db.flush()
    for day, hour, status in ((yesterday, 11, "completed"), (tomorrow, 12, "booked")):
        start = _at(day, hour, 0)
        db.add(
            Appointment(
                business_id=business.id,
                service_id=haircut.id,
                customer_id=extra_customer.id,
                start_time=start,
                end_time=start + timedelta(minutes=haircut.duration_min),
                status=status,
            )
        )


def _create_physio(db) -> None:
    business = Business(
        name="City Physio",
        slug="city-physio",
        phone="+919811100002",
        plan="starter",
    )
    db.add(business)
    db.flush()
    db.add(
        User(
            business_id=business.id,
            email=PHYSIO_EMAIL,
            password_hash=hash_password(PHYSIO_PASSWORD),
            role="owner",
        )
    )
    session = Service(business_id=business.id, name="Physio Session", duration_min=45, price=900)
    db.add(session)
    db.flush()
    _add_hours(db, business.id, range(0, 5), "09:00", "17:00")
    customer = Customer(business_id=business.id, name="Rahul G", phone="+919820000001")
    db.add(customer)
    db.flush()
    today = datetime.now(business_zone()).date()
    start = _at(today, 11, 0)
    db.add(
        Appointment(
            business_id=business.id,
            service_id=session.id,
            customer_id=customer.id,
            start_time=start,
            end_time=start + timedelta(minutes=45),
            status="booked",
        )
    )


if __name__ == "__main__":
    seed()
    print("Seeded Glow Salon (glow-salon) and City Physio (city-physio).")
    print(f"  {GLOW_EMAIL} / {GLOW_PASSWORD}")
    print(f"  {PHYSIO_EMAIL} / {PHYSIO_PASSWORD}")
