"""Application settings loaded from environment variables."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/core/config.py -> repo root is 3 levels up
BACKEND_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = BACKEND_ROOT.parent


class Settings(BaseSettings):
    """Central configuration for the backend."""

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "SIH26028 Train ETA API"
    app_version: str = "0.1.0"
    api_v1_prefix: str = "/api/v1"
    log_level: str = "INFO"

    database_url: str = "postgresql://postgres:postgres@localhost:5432/train_eta"
    database_echo: bool = False

    cors_origins: str = (
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:43124,"
        "http://127.0.0.1:43124,https://sih-2026-project-rust.vercel.app"
    )

    repo_root: Path = REPO_ROOT
    ml_model_path: Path = REPO_ROOT / "ml" / "models" / "xgboost_eta_v1.joblib"
    data_raw_path: Path = REPO_ROOT / "data" / "raw"
    data_processed_path: Path = REPO_ROOT / "data" / "processed"

    simulator_update_interval: float = 5.0
    simulator_event_probability: float = 0.2

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
