from datetime import datetime, timedelta

from app.database import SessionLocal
from app.models import Appointment, Customer

from tests.helpers import TZ, add_service, free_slots, next_open_day, setup_salon


def test_dashboard_status_stats_week_and_reminders(client):
    auth, headers, service = setup_salon(client)
    slug = auth["business"]["slug"]
    day = next_open_day()
    slots = free_slots(client, slug, service["id"], day)
    customers = [("Priya S", "+919111111111"), ("Amit K", "+919111111112"), ("Neha R", "+919111111113")]
    booking_ids = []
    for slot, (name, phone) in zip(slots[:3], customers):
        response = client.post(
            f"/public/{slug}/book",
            json={
                "service_id": service["id"],
                "start": slot["start"],
                "customer_name": name,
                "customer_phone": phone,
            },
        )
        assert response.status_code == 201, response.text
        booking_ids.append(response.json()["booking_id"])

    completed = client.patch(f"/appointments/{booking_ids[0]}", json={"status": "completed"}, headers=headers)
    no_show = client.patch(f"/appointments/{booking_ids[1]}", json={"status": "no_show"}, headers=headers)
    assert completed.status_code == 200
    assert no_show.status_code == 200

    listed = client.get("/appointments", params={"date": day.isoformat()}, headers=headers)
    by_id = {row["id"]: row["status"] for row in listed.json()}
    assert by_id[booking_ids[0]] == "completed"
    assert by_id[booking_ids[1]] == "no_show"
    assert by_id[booking_ids[2]] == "booked"

    stats = client.get("/stats", params={"from": day.isoformat(), "to": day.isoformat()}, headers=headers)
    assert stats.status_code == 200, stats.text
    body = stats.json()
    assert body["bookings"] == 3
    assert body["completed"] == 1
    assert body["no_shows"] == 1
    assert body["booked"] == 1
    assert body["cancelled"] == 0
    assert body["no_show_rate"] == round(1 / 3, 4)
    # No-show is not counted in estimated revenue. Two paying visits at 500.
    assert body["estimated_revenue"] == 1000

    week = client.get("/appointments/week", params={"start": day.isoformat()}, headers=headers)
    assert week.status_code == 200, week.text
    days = week.json()["days"]
    assert len(days) == 7
    assert days[0]["date"] == day.isoformat()
    assert len(days[0]["appointments"]) == 3
    assert days[1]["appointments"] == []

    # A visit 30 minutes from now shows up in the 2-hour reminder hook. Tomorrow does not.
    zone_now = datetime.now(TZ)
    soon = zone_now + timedelta(minutes=30)
    later = zone_now + timedelta(days=2)
    db = SessionLocal()
    try:
        customer = Customer(business_id=auth["business"]["id"], name="Soon C", phone="+919111111119")
        db.add(customer)
        db.flush()
        db.add(
            Appointment(
                business_id=auth["business"]["id"],
                service_id=service["id"],
                customer_id=customer.id,
                start_time=soon,
                end_time=soon + timedelta(minutes=60),
                status="booked",
            )
        )
        db.add(
            Appointment(
                business_id=auth["business"]["id"],
                service_id=service["id"],
                customer_id=customer.id,
                start_time=later,
                end_time=later + timedelta(minutes=60),
                status="booked",
            )
        )
        db.commit()
    finally:
        db.close()

    reminders = client.get("/appointments/reminders", params={"hours": 2}, headers=headers)
    assert reminders.status_code == 200, reminders.text
    names = [item["appointment"]["customer_name"] for item in reminders.json()]
    assert names == ["Soon C"]
    assert reminders.json()[0]["whatsapp_url"].startswith("https://wa.me/")
    assert "Reminder" in reminders.json()[0]["message"]


def test_services_and_working_hours_crud(client):
    _auth, headers, service = setup_salon(client)
    created = add_service(client, headers, name="Facial", duration_min=45, price=800)
    renamed = client.patch(
        f"/services/{created['id']}",
        json={"name": "Glow Facial", "price": 900},
        headers=headers,
    )
    assert renamed.status_code == 200, renamed.text
    assert renamed.json()["name"] == "Glow Facial"
    assert renamed.json()["price"] == 900
    assert renamed.json()["duration_min"] == 45

    removed = client.delete(f"/services/{created['id']}", headers=headers)
    assert removed.status_code == 204
    names = [row["name"] for row in client.get("/services", headers=headers).json()]
    assert names == ["Haircut"]

    # The original service has no appointments yet, so it can be deleted too.
    # Book one first and deletion must fail.
    day = next_open_day()
    me = client.get("/auth/me", headers=headers).json()
    slot = free_slots(client, me["business"]["slug"], service["id"], day)[0]
    booked = client.post(
        f"/public/{me['business']['slug']}/book",
        json={
            "service_id": service["id"],
            "start": slot["start"],
            "customer_name": "Priya S",
            "customer_phone": "9876543210",
        },
    )
    assert booked.status_code == 201, booked.text
    blocked = client.delete(f"/services/{service['id']}", headers=headers)
    assert blocked.status_code == 409
    assert blocked.json()["code"] == "SERVICE_IN_USE"

    bad_hours = client.put(
        "/working-hours",
        json={"hours": [{"weekday": 1, "open_time": "18:00", "close_time": "09:00"}]},
        headers=headers,
    )
    assert bad_hours.status_code == 422

    duplicate = client.put(
        "/working-hours",
        json={
            "hours": [
                {"weekday": 1, "open_time": "10:00", "close_time": "12:00"},
                {"weekday": 1, "open_time": "13:00", "close_time": "17:00"},
            ]
        },
        headers=headers,
    )
    assert duplicate.status_code == 400
    assert duplicate.json()["code"] == "DUPLICATE_DAY"

    saved = client.put(
        "/working-hours",
        json={"hours": [{"weekday": 2, "open_time": "09:30", "close_time": "16:00"}]},
        headers=headers,
    )
    assert saved.status_code == 200, saved.text
    assert saved.json()["hours"] == [{"weekday": 2, "open_time": "09:30", "close_time": "16:00"}]
