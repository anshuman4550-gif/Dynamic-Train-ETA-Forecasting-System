"""Tests for application configuration."""

from pathlib import Path

from app.core.config import Settings


def test_settings_defaults() -> None:
    settings = Settings()
    assert settings.log_level == "INFO"
    assert "postgresql" in settings.database_url


def test_settings_custom_paths() -> None:
    settings = Settings(
        ml_model_path=Path("/tmp/models"),
        data_raw_path=Path("/tmp/raw"),
    )
    assert settings.ml_model_path == Path("/tmp/models")
    assert settings.data_raw_path == Path("/tmp/raw")
