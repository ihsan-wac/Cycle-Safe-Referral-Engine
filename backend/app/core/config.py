"""Application configuration using Pydantic Settings."""

from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # App
    app_name: str = "Cycle-Safe Referral Engine"
    app_version: str = "0.1.0"
    debug: bool = False

    # Database
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/referral_db"
    database_echo: bool = False

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Referral Settings
    referral_velocity_limit: int = 10  # Max referrals per hour
    referral_max_depth: int = 3  # Max reward propagation depth
    referral_reward_percentages: List[float] = [50.0, 30.0, 20.0]  # Level 1, 2, 3
    referral_base_reward: float = 100.0

    # Security
    cors_origins: List[str] = ["http://localhost:5173", "http://localhost:3000"]

    @property
    def sync_database_url(self) -> str:
        """Get synchronous database URL for migrations."""
        return self.database_url.replace("+asyncpg", "+psycopg2")


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
