"""Central configuration — every environment variable in one place."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # --- optional LLM narrative layer (OFF by default) ---
    openai_api_key: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"
    llm_timeout_seconds: float = 15.0

    # --- server ---
    host: str = "127.0.0.1"
    port: int = 8000
    docs_enabled: bool = True

    # --- security ---
    cors_allow_origins: str = ""  # comma-separated; empty = same-origin only
    rate_limit_check: int = 30  # requests per minute per IP
    rate_limit_logs: int = 10

    # --- hard input limits (server-side, mirrored in the client) ---
    max_message_bytes: int = 20_000  # 20 KB
    max_log_bytes: int = 5_000_000  # 5 MB
    max_csv_rows: int = 50_000

    # --- "Keputusan salah?" reports (redacted, opt-in) ---
    feedback_dir: str = str(BASE_DIR.parent / "data" / "feedback")

    @property
    def llm_enabled(self) -> bool:
        return bool(self.openai_api_key.strip())

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.cors_allow_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


def rules_path(name: str) -> Path:
    return BASE_DIR / "rules" / name


def sample_data_path(name: str) -> Path:
    return BASE_DIR / "sample_data" / name
