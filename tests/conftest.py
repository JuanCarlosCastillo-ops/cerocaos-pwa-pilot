from __future__ import annotations

import os
from pathlib import Path

os.environ["DATABASE_PATH"] = str(Path("data/test_cerocaos.sqlite3"))
os.environ["APP_MODE"] = "pilot"

import pytest  # noqa: E402

from app import db  # noqa: E402


@pytest.fixture(autouse=True)
def clean_database():
    db.init_db()
    db.reset_all_data()
    yield
    db.reset_all_data()


@pytest.fixture
def pilot_user():
    return db.create_user(
        display_name="Ana Piloto",
        phone_or_alias="ana-piloto",
        currency="USD",
        main_goal="controlar gastos",
        mode="pilot",
        monthly_budget=300,
    )
