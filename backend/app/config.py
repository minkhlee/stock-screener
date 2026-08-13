from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+psycopg2://screener:screener@localhost:5432/stock_screener"
    fireant_token: str = ""
    enable_scheduler: bool = False
    log_level: str = "INFO"
    source_priority: list[str] = ["vnstock", "fireant", "vietstock"]
    ingestion_throttle_seconds: float = 0.5
    api_cors_origins: list[str] = ["*", "http://localhost:3000", "http://127.0.0.1:3000"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
