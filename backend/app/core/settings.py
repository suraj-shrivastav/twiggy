"""Startup-validated configuration. AI provider settings are optional until Genie runs."""

from functools import lru_cache
from pathlib import Path
from typing import Self

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_ENV = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT_ENV, env_ignore_empty=True, extra="ignore", hide_input_in_errors=True
    )

    app_env: str = "development"
    app_base_url: str = "http://localhost:3000"
    api_base_url: str = "http://localhost:8000"
    app_timezone: str = "Asia/Kolkata"
    log_level: str = "INFO"
    sse_keepalive_seconds: float = Field(default=20, gt=0)
    enable_sse_smoke: bool = False
    web_dir: str | None = None  # the exported web app; the Docker image sets it

    database_url: SecretStr | None = None

    supabase_url: str | None = None
    supabase_publishable_key: SecretStr | None = None
    supabase_auth_redirect_url: str = "http://localhost:3000/api/auth/callback"

    session_secret: SecretStr | None = None
    web_session_ttl_seconds: int = Field(default=604800, gt=0, le=2592000)
    # Set only behind a proxy that overwrites this header, for example fly-client-ip.
    client_ip_header: str | None = None
    csrf_secret: SecretStr | None = None
    token_digest_secret: SecretStr | None = None
    data_encryption_key: SecretStr | None = None
    data_encryption_key_version: int = 1
    rate_limit_ip_secret: SecretStr | None = None

    mcp_server_url: str = "http://localhost:8000/mcp"
    mcp_allowed_origins: str = "http://localhost:3000,http://localhost:8000"
    mcp_external_token_ttl_seconds: int = Field(default=2592000, gt=0, le=2592000)  # 30 days
    mcp_delegated_token_ttl_seconds: int = Field(default=600, gt=0, le=600)
    eval_token_ttl_seconds: int = Field(default=86400, gt=0, le=86400)
    eval_token_limit_per_minute: int = Field(default=30, gt=0)
    eval_token_limit_per_hour: int = Field(default=120, gt=0)

    sim_accepted_minutes: int = Field(default=2, ge=0)
    sim_preparing_minutes: int = Field(default=5, ge=0)
    sim_out_for_delivery_minutes: int = Field(default=10, ge=0)
    sim_delivered_minutes: int = Field(default=16, ge=0)
    live_tracking_interval_seconds: float = Field(default=300, gt=0)

    llm_base_url: str | None = None
    llm_api_key: SecretStr | None = None
    llm_model: str | None = None
    llm_reasoning_effort: str | None = None
    # The provider's list prices, in US$ per million tokens. They price a call whose cost
    # the provider does not report. Without both, such a call counts as a fixed guess.
    llm_input_usd_per_mtok: float | None = Field(default=None, ge=0)
    llm_output_usd_per_mtok: float | None = Field(default=None, ge=0)
    # Chat stops for this process once its model calls have cost this much.
    llm_spend_cap_usd: float = Field(default=5.0, gt=0)
    embedding_provider: str | None = None
    embedding_base_url: str | None = None
    embedding_api_key: SecretStr | None = None
    embedding_model: str | None = None
    embedding_model_revision: str | None = None
    embedding_dimensions: int | None = Field(default=None, gt=0)
    embedding_send_dimensions: bool = False
    stt_base_url: str | None = None
    stt_api_key: SecretStr | None = None
    stt_model: str | None = None
    # Decides the script of Hindi words. Change it here if a transcript check says so.
    stt_language: str = "hi"
    enable_voice: bool = False
    enable_meal_scheduling: bool = False
    enable_live_tracking: bool = False
    enable_preference_memory: bool = False
    # True lets Genie suggest by the meal time and by the weather in the person's city.
    enable_contextual_suggestions: bool = False
    # Open-Meteo's forecast endpoint. It takes no key, and its free service is for
    # non-commercial use only.
    open_meteo_base_url: str = "https://api.open-meteo.com/v1/forecast"
    # Asked only when Open-Meteo gives nothing, for example when it rate-limits a shared host.
    openweather_api_key: SecretStr | None = None
    tts_base_url: str | None = None
    tts_api_key: SecretStr | None = None
    # The model names the voice too, for example provider-voice.
    tts_model: str | None = None

    def enabled_providers(self) -> set[str]:
        """A client is on only when it has its own key. Nothing is inherited."""
        keys = {
            "llm": self.llm_api_key,
            "embedding": self.embedding_api_key,
            "stt": self.stt_api_key,
            "tts": self.tts_api_key,
        }
        return {name for name, key in keys.items() if key}

    def voice_on(self) -> bool:
        return bool(self.enable_voice and self.stt_api_key and self.stt_base_url and self.stt_model)

    def speech_on(self) -> bool:
        return bool(self.enable_voice and self.tts_api_key and self.tts_base_url and self.tts_model)

    @model_validator(mode="after")
    def enabled_providers_are_complete(self) -> Self:
        extra = {"embedding": ("provider", "model_revision", "dimensions")}
        for name in self.enabled_providers():
            fields = ("base_url", "model", *extra.get(name, ()))
            absent = [f"{name}_{f}" for f in fields if not getattr(self, f"{name}_{f}")]
            if absent:
                raise ValueError(f"{name} has a key but is missing {', '.join(absent)}")
            if not getattr(self, f"{name}_base_url").startswith("https://"):
                raise ValueError(f"{name}_base_url must use https")
        weather_url = self.open_meteo_base_url
        if self.enable_contextual_suggestions and not weather_url.startswith("https://"):
            raise ValueError("open_meteo_base_url must use https")
        return self

    @field_validator("database_url")
    @classmethod
    def database_url_uses_asyncpg(cls, value: SecretStr | None) -> SecretStr | None:
        if value and not value.get_secret_value().startswith("postgresql+asyncpg://"):
            raise ValueError("database URL must start with postgresql+asyncpg://")
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
