from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

AppMode = Literal["demo", "pilot"]

ALLOWED_GOALS = (
    "controlar gastos",
    "organizar pendientes",
    "recordar pagos",
    "ordenar vida diaria",
    "negocio pequeño",
    "familia / casa",
)

ALLOWED_INPUT_MODES = ("escribir", "hablar", "ambos")


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "CeroCaos")
    app_env: str = os.getenv("APP_ENV", "development")
    app_mode: AppMode = os.getenv("APP_MODE", "pilot").lower() if os.getenv("APP_MODE", "pilot").lower() in {"demo", "pilot"} else "pilot"  # type: ignore[assignment]
    database_path: str = os.getenv("DATABASE_PATH", "data/cerocaos.sqlite3")
    default_currency: str = os.getenv("DEFAULT_CURRENCY", "USD")
    default_user_id: str = os.getenv("DEFAULT_USER_ID", "demo-user")

    @property
    def db_path(self) -> Path:
        path = Path(self.database_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        return path


settings = Settings()
