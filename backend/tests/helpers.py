from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Asia/Kolkata")


def next_open_day(start: date | None = None) -> date:
    day = start or (datetime.now(TZ).date() + timedelta(days=1))
    while day.weekday() == 6:
        day += timedelta(days=1)
    return day


def next_sunday() -> date:
    day = datetime.now(TZ).date() + timedelta(days=1)
    while day.weekday() != 6:
        day += timedelta(days=1)
    return day


def register(client, *, slug="glow-salon", email="owner@glowsalon.example", name="Glow Salon", phone="+919800000001"):
    response = client.post(
        "/auth/register",
        json={
            "business_name": name,
            "slug": slug,
            "phone": phone,
            "email": email,
            "password": "password123",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def open_week(client, headers):
    hours = [{"weekday": day, "open_time": "10:00", "close_time": "19:00"} for day in range(6)]
    response = client.put("/working-hours", json={"hours": hours}, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def add_service(client, headers, *, name="Haircut", duration_min=60, price=500):
    response = client.post(
        "/services",
        json={"name": name, "duration_min": duration_min, "price": price},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    return response.json()


def setup_salon(client, **kwargs):
    auth = register(client, **kwargs)
    headers = auth_header(auth["access_token"])
    open_week(client, headers)
    service = add_service(client, headers)
    return auth, headers, service


def free_slots(client, slug, service_id, day: date):
    response = client.get(
        f"/public/{slug}/slots",
        params={"service_id": service_id, "date": day.isoformat()},
    )
    assert response.status_code == 200, response.text
    return response.json()["slots"]
