from app.auth import verify_password
from app.database import SessionLocal
from app.models import User

from tests.helpers import register


def test_register_login_and_password_is_bcrypt(client):
    created = register(client)
    assert created["token_type"] == "bearer"
    assert created["business"]["slug"] == "glow-salon"
    assert created["timezone"] == "Asia/Kolkata"
    assert created["user"]["role"] == "owner"

    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == "owner@glowsalon.example").one()
        assert user.password_hash != "password123"
        assert user.password_hash.startswith("$2")
        assert verify_password("password123", user.password_hash)
        assert not verify_password("wrong-password", user.password_hash)
        assert user.business_id == created["business"]["id"]
    finally:
        db.close()

    logged = client.post(
        "/auth/login",
        json={"email": "owner@glowsalon.example", "password": "password123"},
    )
    assert logged.status_code == 200, logged.text
    token = logged.json()["access_token"]

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["business"]["name"] == "Glow Salon"

    wrong = client.post(
        "/auth/login",
        json={"email": "owner@glowsalon.example", "password": "not-the-password"},
    )
    assert wrong.status_code == 401
    assert wrong.json()["code"] == "INVALID_LOGIN"

    missing = client.get("/auth/me")
    assert missing.status_code == 401
    assert missing.json()["code"] == "UNAUTHORIZED"


def test_duplicate_slug_and_email_are_rejected(client):
    register(client)
    again = client.post(
        "/auth/register",
        json={
            "business_name": "Other",
            "slug": "glow-salon",
            "phone": "+919800000009",
            "email": "other@glowsalon.example",
            "password": "password123",
        },
    )
    assert again.status_code == 409
    assert again.json()["code"] == "SLUG_TAKEN"

    email = client.post(
        "/auth/register",
        json={
            "business_name": "Other",
            "slug": "other-salon",
            "phone": "+919800000009",
            "email": "owner@glowsalon.example",
            "password": "password123",
        },
    )
    assert email.status_code == 409
    assert email.json()["code"] == "EMAIL_TAKEN"


def test_short_password_is_rejected(client):
    response = client.post(
        "/auth/register",
        json={
            "business_name": "Glow Salon",
            "slug": "glow-salon",
            "phone": "9800000001",
            "email": "owner@glowsalon.example",
            "password": "short",
        },
    )
    assert response.status_code == 422
