"""Tests for FastAPI REST endpoints."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.ml.predictor import is_model_loaded, reset_engine
from app.services.state_store import train_state_store

client = TestClient(app)


@pytest.fixture(autouse=True)
def _clear_state_store() -> None:
    train_state_store.clear()
    yield
    train_state_store.clear()


@pytest.fixture(scope="module")
def require_model() -> None:
    if not is_model_loaded():
        pytest.skip("XGBoost model not available")


def test_root() -> None:
    r = client.get("/")
    assert r.status_code == 200
    assert "disclaimer" in r.json()


def test_health() -> None:
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert "model_loaded" in body


def test_list_trains() -> None:
    r = client.get("/api/v1/trains")
    assert r.status_code == 200
    body = r.json()
    assert body["count"] == 10
    assert len(body["trains"]) == 10
    assert body["trains"][0]["train_id"] == 12301


def test_list_trains_metadata_unavailable(monkeypatch: pytest.MonkeyPatch) -> None:
    def _raise_missing() -> list:
        raise FileNotFoundError("trains.json missing")

    monkeypatch.setattr("app.api.routes.trains.list_trains", _raise_missing)
    r = client.get("/api/v1/trains")
    assert r.status_code == 503
    assert "unavailable" in r.json()["detail"].lower()


def test_get_train() -> None:
    r = client.get("/api/v1/trains/12301")
    assert r.status_code == 200
    body = r.json()
    assert body["train_name"] == "Ganga Express"
    assert len(body["route"]) >= 2
    assert body["route"][0]["station_code"] == "PNBE"


def test_get_train_not_found() -> None:
    r = client.get("/api/v1/trains/99999")
    assert r.status_code == 404


def test_get_forecast(require_model: None) -> None:
    r = client.get("/api/v1/trains/12301/forecast")
    assert r.status_code == 200
    body = r.json()
    assert body["train_id"] == 12301
    assert body["predicted_eta_minutes_from_now"] > 0
    assert body["predicted_delay_minutes"] >= 0
    assert body["model_version"] == "xgboost_eta_v1"
    assert len(body["contributing_factors"]) > 0


def test_get_risk(require_model: None) -> None:
    r = client.get("/api/v1/trains/12301/risk")
    assert r.status_code == 200
    body = r.json()
    assert body["train_id"] == 12301
    assert body["risk_level"] in {"LOW", "MEDIUM", "HIGH"}


def test_forecast_changes_with_state(require_model: None) -> None:
    train_state_store.set_state(
        12301,
        {
            "train_id": 12301,
            "current_station": "PNBE",
            "next_station": "ARA",
            "current_delay_minutes": 5.0,
            "current_speed_kmph": 80.0,
            "distance_to_next_station_km": 137.8,
            "historical_section_delay_minutes": 3.0,
            "station_dwell_minutes": 4.0,
            "congestion_level": "Low",
            "weather_condition": "Clear",
            "speed_restriction": 0,
            "unscheduled_stop": 0,
            "preceding_train_delay_minutes": 0.0,
            "remaining_scheduled_minutes": 500.0,
        },
    )
    r1 = client.get("/api/v1/trains/12301/forecast")
    train_state_store.set_state(
        12301,
        {**train_state_store.get_state(12301), "current_delay_minutes": 30.0, "congestion_level": "High"},
    )
    r2 = client.get("/api/v1/trains/12301/forecast")
    assert r1.status_code == 200 and r2.status_code == 200
    assert (
        r2.json()["predicted_delay_minutes"] != r1.json()["predicted_delay_minutes"]
        or r2.json()["predicted_eta_minutes_from_now"] != r1.json()["predicted_eta_minutes_from_now"]
    )


def test_openapi_docs() -> None:
    r = client.get("/openapi.json")
    assert r.status_code == 200
    schema = r.json()
    assert "/api/v1/trains" in schema["paths"]
