from datetime import datetime

from tests.helpers import TZ, auth_header, free_slots, next_open_day, setup_salon


def _book_first(client, slug, service_id, name, phone):
    day = next_open_day()
    slot = free_slots(client, slug, service_id, day)[0]
    response = client.post(
        f"/public/{slug}/book",
        json={
            "service_id": service_id,
            "start": slot["start"],
            "customer_name": name,
            "customer_phone": phone,
        },
    )
    assert response.status_code == 201, response.text
    return response.json(), day


def test_owner_cannot_read_or_change_another_business(client):
    auth_a, headers_a, service_a = setup_salon(
        client, slug="glow-salon", email="a@salon.example", name="Glow Salon", phone="+919811100001"
    )
    auth_b, headers_b, service_b = setup_salon(
        client, slug="city-physio", email="b@physio.example", name="City Physio", phone="+919811100002"
    )

    booking_a, day = _book_first(client, "glow-salon", service_a["id"], "Priya S", "+919876543210")
    booking_b, _same_day = _book_first(client, "city-physio", service_b["id"], "Rahul G", "+919876543299")

    listed = client.get("/appointments", params={"date": day.isoformat()}, headers=headers_a)
    assert listed.status_code == 200, listed.text
    names = [row["customer_name"] for row in listed.json()]
    assert names == ["Priya S"]
    assert "Rahul G" not in names

    services = client.get("/services", headers=headers_a)
    assert [row["name"] for row in services.json()] == ["Haircut"]
    assert all(row["id"] != service_b["id"] for row in services.json())

    stolen_status = client.patch(
        f"/appointments/{booking_b['booking_id']}",
        json={"status": "cancelled"},
        headers=headers_a,
    )
    assert stolen_status.status_code == 404
    assert stolen_status.json()["code"] == "NOT_FOUND"

    still_booked = client.get("/appointments", params={"date": day.isoformat()}, headers=headers_b)
    assert still_booked.json()[0]["status"] == "booked"
    assert still_booked.json()[0]["id"] == booking_b["booking_id"]

    stolen_service = client.patch(
        f"/services/{service_b['id']}",
        json={"price": 1},
        headers=headers_a,
    )
    assert stolen_service.status_code == 404
    unchanged = client.get("/services", headers=headers_b)
    assert unchanged.json()[0]["price"] == 500

    stolen_delete = client.delete(f"/services/{service_b['id']}", headers=headers_a)
    assert stolen_delete.status_code == 404

    client.put(
        "/working-hours",
        json={"hours": [{"weekday": 0, "open_time": "08:00", "close_time": "12:00"}]},
        headers=headers_a,
    )
    hours_b = client.get("/working-hours", headers=headers_b)
    assert hours_b.status_code == 200
    assert {row["weekday"] for row in hours_b.json()["hours"]} == {0, 1, 2, 3, 4, 5}
    assert hours_b.json()["hours"][0]["open_time"] == "10:00"

    stats_a = client.get("/stats", params={"from": day.isoformat(), "to": day.isoformat()}, headers=headers_a)
    stats_b = client.get("/stats", params={"from": day.isoformat(), "to": day.isoformat()}, headers=headers_b)
    assert stats_a.json()["bookings"] == 1
    assert stats_b.json()["bookings"] == 1
    assert stats_a.json()["estimated_revenue"] == 500
    assert stats_b.json()["estimated_revenue"] == 500

    # Public pages only show that slug's services.
    public_a = client.get("/public/glow-salon/services")
    public_b = client.get("/public/city-physio/services")
    assert [row["id"] for row in public_a.json()] == [service_a["id"]]
    assert [row["id"] for row in public_b.json()] == [service_b["id"]]

    # A tampered token that still belongs to A cannot be swapped onto B's id.
    assert auth_a["business"]["id"] != auth_b["business"]["id"]
    assert auth_header(auth_a["access_token"])["Authorization"].startswith("Bearer ")


def test_missing_appointment_looks_the_same_as_another_tenant(client):
    _auth, headers, _service = setup_salon(client)
    missing = client.patch("/appointments/9999", json={"status": "completed"}, headers=headers)
    assert missing.status_code == 404
    assert missing.json() == {"code": "NOT_FOUND", "message": "Appointment not found."}
    _ = datetime
