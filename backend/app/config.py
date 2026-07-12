from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache

from dotenv import load_dotenv


load_dotenv()


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True, slots=True)
class Settings:
    app_name: str
    environment: str
    database_url: str
    cors_origins: tuple[str, ...]
    auto_create_schema: bool
    auto_seed: bool


@lru_cache
def get_settings() -> Settings:
    origins = os.getenv(
        "CORS_ORIGINS",
        "http://127.0.0.1:4173,http://localhost:4173,http://127.0.0.1:5173,http://localhost:5173",
    )
    return Settings(
        app_name=os.getenv("APP_NAME", "Card Vault API"),
        environment=os.getenv("ENVIRONMENT", "development"),
        database_url=os.getenv(
            "DATABASE_URL",
            "postgresql+psycopg://card_vault:card_vault@127.0.0.1:5432/card_vault",
        ),
        cors_origins=tuple(item.strip() for item in origins.split(",") if item.strip()),
        auto_create_schema=_as_bool(os.getenv("AUTO_CREATE_SCHEMA")),
        auto_seed=_as_bool(os.getenv("AUTO_SEED")),
    )
