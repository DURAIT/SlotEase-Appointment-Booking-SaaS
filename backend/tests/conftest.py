"""Tests always talk to slotease_test, never the demo database."""

import os

os.environ["DATABASE_URL"] = "postgresql+psycopg://slotease:slotease@127.0.0.1:5432/slotease_test"
os.environ["JWT_SECRET"] = "test-secret-not-for-production"
os.environ["TIMEZONE"] = "Asia/Kolkata"
os.environ["RESEND_API_KEY"] = ""
os.environ["SMTP_HOST"] = ""
os.environ["PAYMENT_LINK_BASE"] = ""
os.environ["SEED_ON_STARTUP"] = "false"

from app.config import get_settings

get_settings.cache_clear()

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.database import Base, engine
from app.main import app


@pytest.fixture(scope="session", autouse=True)
def _schema():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    engine.dispose()


@pytest.fixture(autouse=True)
def clean_tables():
    table_names = ", ".join(f'"{table.name}"' for table in reversed(Base.metadata.sorted_tables))
    with engine.begin() as connection:
        connection.execute(text(f"TRUNCATE {table_names} RESTART IDENTITY CASCADE"))
    yield


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client
