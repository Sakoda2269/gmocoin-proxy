from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = ROOT_DIR / ".env"


@dataclass(frozen=True)
class Settings:
    host: str
    port: int
    public_base_url: str
    private_base_url: str
    api_key: str | None
    api_secret: str | None
    timeout_seconds: float


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    load_dotenv(ENV_FILE)

    return Settings(
        host=os.getenv("APP_HOST", "127.0.0.1"),
        port=int(os.getenv("APP_PORT", "8000")),
        public_base_url=os.getenv("GMO_PUBLIC_BASE_URL", "https://api.coin.z.com/public").rstrip("/"),
        private_base_url=os.getenv("GMO_PRIVATE_BASE_URL", "https://api.coin.z.com/private").rstrip("/"),
        api_key=os.getenv("GMO_API_KEY"),
        api_secret=os.getenv("GMO_API_SECRET"),
        timeout_seconds=float(os.getenv("GMO_TIMEOUT_SECONDS", "30")),
    )
