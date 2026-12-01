"""Centralized configuration for the Meridian Enterprise Data Platform Accelerator."""

from __future__ import annotations

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class MeridianSettings(BaseSettings):
    """Environment-driven settings for Profile A/B/C execution."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    meridian_env: str = "local"
    meridian_data_dir: Path = Path("data")
    meridian_seed: int = 42
    meridian_scale: str = "small"

    # Simulated local PostgreSQL ERP source
    meridian_postgres_host: str = "localhost"
    meridian_postgres_port: int = 5432
    meridian_postgres_db: str = "meridian_erp"
    meridian_postgres_user: str = "meridian_app"
    meridian_postgres_password: str = "meridian_local_dev_only"

    # Simulated local REST API source
    meridian_api_url: str = "http://127.0.0.1:8000"

    @property
    def raw_dir(self) -> Path:
        return self.meridian_data_dir / "raw"

    @property
    def bronze_dir(self) -> Path:
        return self.meridian_data_dir / "bronze"

    @property
    def silver_dir(self) -> Path:
        return self.meridian_data_dir / "silver"

    @property
    def quarantine_dir(self) -> Path:
        return self.meridian_data_dir / "quarantine"

    @property
    def gold_dir(self) -> Path:
        return self.meridian_data_dir / "gold"

    @property
    def exchange_dir(self) -> Path:
        return self.meridian_data_dir / "exchange"

    @property
    def state_dir(self) -> Path:
        return self.meridian_data_dir / "state"

    @property
    def duckdb_path(self) -> Path:
        return self.meridian_data_dir / "meridian_local.duckdb"

    def ensure_dirs(self) -> None:
        for path in [
            self.meridian_data_dir,
            self.raw_dir,
            self.bronze_dir,
            self.silver_dir,
            self.quarantine_dir,
            self.gold_dir,
            self.exchange_dir,
            self.state_dir,
        ]:
            path.mkdir(parents=True, exist_ok=True)


def get_settings() -> MeridianSettings:
    return MeridianSettings()
