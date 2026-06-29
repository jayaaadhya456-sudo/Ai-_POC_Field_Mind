"""Application configuration (bug-prevention rules #10, #11).

Loaded once from the environment / .env. Refuses to start when the config is
incoherent (e.g. anthropic mode without a key). Secrets live here only and are
never logged — `safe_dict()` masks them.
"""
from __future__ import annotations

from functools import lru_cache

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # LLM
    llm_mode: str = Field(default="stub")  # stub | anthropic | ollama
    anthropic_api_key: str = Field(default="")
    llm_model_reasoning: str = Field(default="claude-sonnet-4-6")
    llm_model_fast: str = Field(default="claude-haiku-4-5-20251001")
    ollama_host: str = Field(default="http://localhost:11434")
    ollama_model: str = Field(default="llama3.1:8b")

    # Database
    database_url: str = Field(
        default="postgresql+psycopg://fieldmind:change-me@localhost:5432/fieldmind"
    )

    # Redis
    redis_url: str = Field(default="redis://localhost:6379/0")

    # Maps
    use_google_maps: bool = Field(default=False)
    google_maps_api_key: str = Field(default="")

    # Auth
    jwt_secret: str = Field(default="dev-secret-change-in-production")
    jwt_expire_seconds: int = Field(default=3600)

    # Domain pack — selects the industry vocabulary/rules/branding (one product,
    # re-skinned per client). "telecom" (default) | "renewable" | "facilities".
    domain: str = Field(default="telecom")

    # Behaviour
    optimizer_seed: int = Field(default=42)
    truck_roll_cost_eur: float = Field(default=230.0)
    demo_mode: bool = Field(default=True)
    tz: str = Field(default="UTC")
    # When a technician declines / no-acks, immediately re-run the deterministic
    # dispatcher and assign the next-best eligible technician down the ranking.
    # False = legacy behaviour (job returns to the dispatch queue for manual action).
    auto_reassign_on_decline: bool = Field(default=True)

    # Production toggles
    auto_create_tables: bool = Field(default=True)  # dev convenience; set False in prod (use Alembic)
    cors_origins: str = Field(default="*")  # comma-separated allowed origins; "*" = any (dev)
    llm_cache_enabled: bool = Field(default=True)  # cache live LLM extractions for deterministic replay
    rate_limit_per_min: int = Field(default=0)  # 0 = disabled; e.g. 120 to cap requests/min/IP
    log_level: str = Field(default="INFO")

    @property
    def cors_origin_list(self) -> list[str]:
        if self.cors_origins.strip() == "*":
            return ["*"]
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @model_validator(mode="after")
    def _check_coherent(self) -> "Settings":
        if self.llm_mode == "anthropic" and not self.anthropic_api_key:
            raise ValueError(
                "LLM_MODE=anthropic requires ANTHROPIC_API_KEY. "
                "Set the key in .env or switch to LLM_MODE=stub."
            )
        if self.use_google_maps and not self.google_maps_api_key:
            raise ValueError(
                "USE_GOOGLE_MAPS=true requires GOOGLE_MAPS_API_KEY. "
                "Set the key or use the built-in haversine fallback (USE_GOOGLE_MAPS=false)."
            )
        return self

    def safe_dict(self) -> dict:
        """Settings with secrets masked — safe to log (bug-prevention rule #11)."""
        masked = {"anthropic_api_key", "google_maps_api_key", "jwt_secret"}
        out = {}
        for k, v in self.model_dump().items():
            out[k] = "***" if k in masked and v else v
        return out


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
