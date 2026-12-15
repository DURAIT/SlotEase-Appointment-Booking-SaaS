from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from app.config import get_settings

from tests.helpers import add_service, free_slots, next_open_day, next_sunday, setup_salon

TZ = ZoneInfo("Asia/Kolkata")


def test_slots_follow_working_hours_duration_and_bookings(client):
    auth, headers, service = setup_salon(client)
    slug = auth["business"]["slug"]
    day = next_open_day()

    slots = free_slots(client, slug, service["id"], day)
    labels = [slot["label"] for slot in slots]
    assert labels[0] == "10:00 AM"
    assert labels[-1] == "6:00 PM"
    assert "9:00 AM" not in labels
    assert "7:00 PM" not in labels
    assert len(labels) == 9  # 10:00 through 18:00, 60 minutes each

    sunday = next_sunday()
    assert free_slots(client, slug, service["id"], sunday) == []

    # A shorter window and a 45-minute service only yields starts that finish on time.
    client.put(
        "/working-hours",
        json={"hours": [{"weekday": day.weekday(), "open_time": "10:00", "close_time": "12:00"}]},
        headers=headers,
    )
    short = add_service(client, headers, name="Trim", duration_min=45, price=300)
    short_slots = free_slots(client, slug, short["id"], day)
    assert [slot["label"] for slot in short_slots] == ["10:00 AM", "10:45 AM"]


def test_booked_slot_is_removed_overlap_blocks_other_service_and_cancel_frees_it(client):
    auth, headers, haircut = setup_salon(client)
    slug = auth["business"]["slug"]
    beard = add_service(client, headers, name="Beard", duration_min=30, price=250)
    day = next_open_day()

    haircut_slots = free_slots(client, slug, haircut["id"], day)
    eleven = next(slot for slot in haircut_slots if slot["label"] == "11:00 AM")
    booked = client.post(
        f"/public/{slug}/book",
        json={
            "service_id": haircut["id"],
            "start": eleven["start"],
            "customer_name": "Priya S",
            "customer_phone": "+919876543210",
        },
    )
    assert booked.status_code == 201, booked.text
    body = booked.json()
    assert isinstance(body["booking_id"], int)
    assert body["message"].startswith("Your Haircut is booked for ")
    assert "We'll see you at Glow Salon." in body["message"]
    assert body["whatsapp_url"].startswith("https://wa.me/919811") or body["whatsapp_url"].startswith(
        "https://wa.me/919800000001"
    )
    assert "text=" in body["whatsapp_url"]
    assert body["payment_url"] is None

    remaining = free_slots(client, slug, haircut["id"], day)
    assert "11:00 AM" not in [slot["label"] for slot in remaining]

    beard_slots = free_slots(client, slug, beard["id"], day)
    beard_labels = [slot["label"] for slot in beard_slots]
    assert "11:00 AM" not in beard_labels
    assert "11:30 AM" not in beard_labels
    assert "10:30 AM" in beard_labels
    assert "12:00 PM" in beard_labels

    # A no-show still occupies the time. Cancelling frees it.
    marked = client.patch(
        f"/appointments/{body['booking_id']}",
        json={"status": "no_show"},
        headers=headers,
    )
    assert marked.status_code == 200
    assert "11:00 AM" not in [slot["label"] for slot in free_slots(client, slug, haircut["id"], day)]

    cancelled = client.patch(
        f"/appointments/{body['booking_id']}",
        json={"status": "cancelled"},
        headers=headers,
    )
    assert cancelled.status_code == 200
    assert "11:00 AM" in [slot["label"] for slot in free_slots(client, slug, haircut["id"], day)]

    again = client.post(
        f"/public/{slug}/book",
        json={
            "service_id": haircut["id"],
            "start": eleven["start"],
            "customer_name": "Amit K",
            "customer_phone": "9876543211",
        },
    )
    assert again.status_code == 201, again.text


def test_second_booking_same_slot_is_409(client):
    auth, _headers, service = setup_salon(client)
    slug = auth["business"]["slug"]
    day = next_open_day()
    slot = free_slots(client, slug, service["id"], day)[0]
    payload = {
        "service_id": service["id"],
        "start": slot["start"],
        "customer_name": "Priya S",
        "customer_phone": "+919876543210",
    }
    first = client.post(f"/public/{slug}/book", json=payload)
    assert first.status_code == 201, first.text

    payload["customer_name"] = "Amit K"
    payload["customer_phone"] = "+919876543211"
    second = client.post(f"/public/{slug}/bookings", json=payload)
    assert second.status_code == 409
    assert second.json() == {
        "code": "SLOT_TAKEN",
        "message": "This slot was just booked. Please pick another time.",
    }


def test_closed_day_and_off_grid_time_are_rejected(client):
    auth, _headers, service = setup_salon(client)
    slug = auth["business"]["slug"]
    sunday = next_sunday()
    start = datetime.combine(sunday, datetime.min.time(), tzinfo=TZ).replace(hour=10)
    response = client.post(
        f"/public/{slug}/book",
        json={
            "service_id": service["id"],
            "start": start.isoformat(),
            "customer_name": "Priya S",
            "customer_phone": "9876543210",
        },
    )
    assert response.status_code == 400
    assert response.json()["code"] == "SLOT_INVALID"

    day = next_open_day()
    odd = datetime.combine(day, datetime.min.time(), tzinfo=TZ).replace(hour=10, minute=15)
    response = client.post(
        f"/public/{slug}/book",
        json={
            "service_id": service["id"],
            "start": odd.isoformat(),
            "customer_name": "Priya S",
            "customer_phone": "9876543210",
        },
    )
    assert response.status_code == 400
    assert response.json()["code"] == "SLOT_INVALID"


def test_email_failure_does_not_fail_booking(client, monkeypatch):
    def boom(*_args, **_kwargs):
        raise RuntimeError("smtp down")

    monkeypatch.setattr("app.notifications.send_owner_email", boom)
    auth, _headers, service = setup_salon(client)
    slug = auth["business"]["slug"]
    slot = free_slots(client, slug, service["id"], next_open_day())[0]
    response = client.post(
        f"/public/{slug}/book",
        json={
            "service_id": service["id"],
            "start": slot["start"],
            "customer_name": "Priya S",
            "customer_phone": "9876543210",
        },
    )
    assert response.status_code == 201, response.text
    assert response.json()["whatsapp_url"].startswith("https://wa.me/")


def test_payment_hook_when_configured(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "payment_link_base", "https://pay.example/b")
    auth, _headers, service = setup_salon(client)
    slug = auth["business"]["slug"]
    slot = free_slots(client, slug, service["id"], next_open_day())[0]
    response = client.post(
        f"/public/{slug}/book",
        json={
            "service_id": service["id"],
            "start": slot["start"],
            "customer_name": "Priya S",
            "customer_phone": "9876543210",
        },
    )
    assert response.status_code == 201, response.text
    booking_id = response.json()["booking_id"]
    assert response.json()["payment_url"] == f"https://pay.example/b/{booking_id}"


def test_service_from_another_business_cannot_be_booked_on_this_page(client):
    auth_a, _headers_a, _service_a = setup_salon(client)
    _auth_b, _headers_b, service_b = setup_salon(
        client,
        slug="city-physio",
        email="physio@city.example",
        name="City Physio",
        phone="+919800000002",
    )
    day = next_open_day()
    start = datetime.combine(day, datetime.min.time(), tzinfo=TZ).replace(hour=10)
    response = client.post(
        f"/public/{auth_a['business']['slug']}/book",
        json={
            "service_id": service_b["id"],
            "start": start.isoformat(),
            "customer_name": "Priya S",
            "customer_phone": "9876543210",
        },
    )
    assert response.status_code == 404
    assert response.json()["code"] == "NOT_FOUND"


def test_past_slot_is_hidden(client, monkeypatch):
    auth, _headers, service = setup_salon(client)
    day = next_open_day()
    frozen = datetime.combine(day, datetime.min.time(), tzinfo=TZ).replace(hour=15)

    def frozen_now(zone=None):
        return frozen

    monkeypatch.setattr("app.slots.current_time", frozen_now)
    labels = [slot["label"] for slot in free_slots(client, auth["business"]["slug"], service["id"], day)]
    assert "10:00 AM" not in labels
    assert "3:00 PM" not in labels
    assert "4:00 PM" in labels
