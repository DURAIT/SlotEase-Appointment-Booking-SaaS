from app.auth import verify_password
from app.database import SessionLocal
from app.models import User
from app.seed import PHYSIO_EMAIL, PHYSIO_PASSWORD, GLOW_EMAIL, GLOW_PASSWORD, seed


def test_seed_is_idempotent_and_tenants_stay_separate(client):
    seed()
    seed()

    glow = client.post("/auth/login", json={"email": GLOW_EMAIL, "password": GLOW_PASSWORD})
    physio = client.post("/auth/login", json={"email": PHYSIO_EMAIL, "password": PHYSIO_PASSWORD})
    assert glow.status_code == 200, glow.text
    assert physio.status_code == 200, physio.text

    glow_headers = {"Authorization": f"Bearer {glow.json()['access_token']}"}
    physio_headers = {"Authorization": f"Bearer {physio.json()['access_token']}"}

    services = client.get("/public/glow-salon/services")
    names = {row["name"] for row in services.json()}
    assert names == {"Haircut", "Beard", "Facial", "Hair Spa"}

    glow_today = client.get("/appointments", headers=glow_headers)
    assert glow_today.status_code == 200
    assert len(glow_today.json()) == 12
    assert {row["customer_name"] for row in glow_today.json()} >= {"Priya S", "Amit K"}
    assert "Rahul G" not in {row["customer_name"] for row in glow_today.json()}

    physio_today = client.get("/appointments", headers=physio_headers)
    assert [row["customer_name"] for row in physio_today.json()] == ["Rahul G"]
    assert "Priya S" not in {row["customer_name"] for row in physio_today.json()}

    stats = client.get("/stats", headers=glow_headers)
    assert stats.status_code == 200, stats.text
    # 12 visits, one no-show haircut (500) left out of the estimate.
    # 5 haircuts + 4 beards + 2 facials + 1 spa = 6300, minus the no-show.
    assert stats.json()["bookings"] == 12
    assert stats.json()["no_shows"] == 1
    assert stats.json()["estimated_revenue"] == 5800

    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == GLOW_EMAIL).one()
        assert user.password_hash.startswith("$2")
        assert verify_password(GLOW_PASSWORD, user.password_hash)
        assert db.query(User).filter(User.email == GLOW_EMAIL).count() == 1
    finally:
        db.close()

    missing = client.get("/public/no-such-salon")
    assert missing.status_code == 404
    assert missing.json()["code"] == "NOT_FOUND"
