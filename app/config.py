from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel, Field


ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"
MODEL_DIR = DATA_DIR / "models"
DATABASE_URL = f"sqlite:///{ROOT_DIR / 'stock_ai_analyzer.db'}"


class Settings(BaseModel):
    tossinvest_client_id: str | None = Field(default=None)
    tossinvest_client_secret: str | None = Field(default=None)
    tossinvest_account: str | None = Field(default=None)
    toss_enable_trading: bool = Field(default=False)

    @property
    def credentials_ready(self) -> bool:
        return bool(self.tossinvest_client_id and self.tossinvest_client_secret)

    @property
    def account_ready(self) -> bool:
        return bool(self.tossinvest_account)


def _to_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


@lru_cache
def get_settings() -> Settings:
    load_dotenv(ROOT_DIR / ".env")
    return Settings(
        tossinvest_client_id=os.getenv("TOSSINVEST_CLIENT_ID") or None,
        tossinvest_client_secret=os.getenv("TOSSINVEST_CLIENT_SECRET") or None,
        tossinvest_account=os.getenv("TOSSINVEST_ACCOUNT") or None,
        toss_enable_trading=_to_bool(os.getenv("TOSS_ENABLE_TRADING"), False),
    )
