import threading
import time
from datetime import datetime, timedelta

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.booking import create_booking
from app.database import SessionLocal, engine
from app.errors import APIError
from app.models import Appointment, Business, Customer, Service

from tests.helpers import TZ, add_service, free_slots, next_open_day, setup_salon


def _race_same_slot(start: datetime, business_id: int, service_id: int) -> list[int]:
    barrier = threading.Barrier(2)
    results: list[int] = []
    errors: list[BaseException] = []

    def attempt(phone: str) -> None:
        db = SessionLocal()
        try:
            barrier.wait(5)
            business = db.get(Business, business_id)
            assert business is not None
            create_booking(db, business, service_id, start, "Racer", phone)
            db.commit()
            results.append(201)
        except APIError as exc:
            db.rollback()
            results.append(exc.status)
        except Exception as exc:
            db.rollback()
            errors.append(exc)
        finally:
            db.close()

    threads = [
        threading.Thread(target=attempt, args=(f"+91970000000{index}",))
        for index in (1, 2)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert errors == []
    return results


def test_two_concurrent_bookings_one_wins_one_409(client):
    auth, _headers, service = setup_salon(client)
    day = next_open_day()
    slots = free_slots(client, auth["business"]["slug"], service["id"], day)
    assert len(slots) >= 5

    for slot in slots[:5]:
        start = datetime.fromisoformat(slot["start"])
        results = _race_same_slot(start, auth["business"]["id"], service["id"])
        assert sorted(results) == [201, 409], results


def test_overlapping_slot_under_lock_returns_409(client):
    """A 10:30 beard visit must lose if a 10:00–11:00 haircut commits while it waits."""
    auth, headers, haircut = setup_salon(client, slug="race-salon", email="race@salon.example", name="Race Salon")
    beard = add_service(client, headers, name="Beard", duration_min=30, price=200)
    day = next_open_day()
    hair_start = datetime.combine(day, datetime.min.time(), tzinfo=TZ).replace(hour=10)
    beard_start = hair_start + timedelta(minutes=30)
    business_id = auth["business"]["id"]

    locked = threading.Event()
    outcome: dict[str, int] = {}
    errors: list[BaseException] = []

    def holder() -> None:
        db = SessionLocal()
        try:
            db.execute(text("SELECT pg_advisory_xact_lock(CAST(:key AS bigint))"), {"key": business_id})
            service = db.get(Service, haircut["id"])
            customer = Customer(business_id=business_id, name="Holder", phone="+919700000099")
            db.add(customer)
            db.flush()
            db.add(
                Appointment(
                    business_id=business_id,
                    service_id=service.id,
                    customer_id=customer.id,
                    start_time=hair_start,
                    end_time=hair_start + timedelta(minutes=service.duration_min),
                    status="booked",
                )
            )
            db.flush()
            locked.set()
            time.sleep(0.8)
            db.commit()
        except Exception as exc:
            db.rollback()
            errors.append(exc)
        finally:
            db.close()

    def challenger() -> None:
        assert locked.wait(5)
        time.sleep(0.05)
        db = SessionLocal()
        try:
            business = db.get(Business, business_id)
            create_booking(db, business, beard["id"], beard_start, "Challenger", "+919700000098")
            db.commit()
            outcome["status"] = 201
        except APIError as exc:
            db.rollback()
            outcome["status"] = exc.status
        except Exception as exc:
            db.rollback()
            errors.append(exc)
        finally:
            db.close()

    first = threading.Thread(target=holder)
    second = threading.Thread(target=challenger)
    first.start()
    second.start()
    first.join()
    second.join()

    assert errors == [], errors
    assert outcome["status"] == 409
    db = SessionLocal()
    try:
        count = db.query(Appointment).filter(Appointment.business_id == business_id).count()
        assert count == 1
    finally:
        db.close()


def test_database_unique_index_rejects_second_insert(client):
    auth, headers, service = setup_salon(client)
    day = next_open_day()
    start = datetime.combine(day, datetime.min.time(), tzinfo=TZ).replace(hour=10)
    business_id = auth["business"]["id"]

    db = SessionLocal()
    try:
        customer = Customer(business_id=business_id, name="Priya S", phone="+919876543210")
        db.add(customer)
        db.flush()
        db.add(
            Appointment(
                business_id=business_id,
                service_id=service["id"],
                customer_id=customer.id,
                start_time=start,
                end_time=start + timedelta(hours=1),
                status="booked",
            )
        )
        db.commit()

        other = Customer(business_id=business_id, name="Amit K", phone="+919876543211")
        db.add(other)
        db.flush()
        db.add(
            Appointment(
                business_id=business_id,
                service_id=service["id"],
                customer_id=other.id,
                start_time=start,
                end_time=start + timedelta(hours=1),
                status="booked",
            )
        )
        try:
            db.commit()
            raised = False
        except IntegrityError:
            db.rollback()
            raised = True
        assert raised
    finally:
        db.close()

    with engine.connect() as connection:
        definitions = connection.execute(
            text("SELECT indexdef FROM pg_indexes WHERE tablename = 'appointments'")
        ).scalars().all()
    unique = [item for item in definitions if "UNIQUE" in item.upper() and "start_time" in item]
    assert unique, definitions
    assert any("cancelled" in item for item in unique)
