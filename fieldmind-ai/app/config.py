"""Runtime configuration. All external integrations are optional — absence flips
the system into deterministic, offline "heuristic" mode (see 10-POC §8/§9)."""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # LLM
    anthropic_api_key: str = ""
    agent_model: str = "claude-opus-4-8"
    classify_model: str = "claude-haiku-4-5-20251001"

    # Integrations
    google_maps_api_key: str = ""
    openweather_api_key: str = ""

    # Storage
    database_url: str = "sqlite:///./fieldmind.db"

    # Demo / behaviour
    demo_city: str = "Bengaluru"
    demo_vertical: str = "telecom"
    autonomy_confidence_threshold: float = 0.75
    optimizer_time_limit_ms: int = 1500

    # Auth / RBAC (off by default so the demo is one-command)
    auth_enabled: bool = False
    jwt_secret: str = "dev-secret-change-me"

    @property
    def llm_enabled(self) -> bool:
        return bool(self.anthropic_api_key)

    @property
    def maps_enabled(self) -> bool:
        return bool(self.google_maps_api_key)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
