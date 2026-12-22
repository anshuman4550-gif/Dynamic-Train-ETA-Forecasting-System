"""Tests for prediction and model metrics endpoints."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.ml.predictor import is_model_loaded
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


def test_model_metrics() -> None:
    r = client.get("/api/v1/model/metrics")
    assert r.status_code == 200
    body = r.json()
    assert body["selected_model"] == "xgboost"
    assert "comparison" in body
    assert body["comparison"]["xgboost"]["delay_mae_minutes"] < 5.0


def test_predict_eta(require_model: None) -> None:
    r = client.post(
        "/api/v1/predict",
        json={
            "train_id": 12301,
            "current_station": "PNBE",
            "next_station": "ARA",
            "current_delay_minutes": 5.0,
            "current_speed_kmph": 80.0,
            "congestion_level": "Low",
            "weather_condition": "Clear",
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["train_id"] == 12301
    assert body["predicted_eta_minutes_from_now"] > 0
    assert body["predicted_delay_minutes"] >= 0
    assert body["eta_formula"] == "remaining_scheduled_minutes + predicted_future_delay"
    assert len(body["contributing_factors"]) >= 4


def test_predict_eta_invalid_station(require_model: None) -> None:
    r = client.post(
        "/api/v1/predict",
        json={
            "train_id": 12301,
            "current_station": "INVALID",
            "next_station": "ARA",
            "current_delay_minutes": 0,
            "current_speed_kmph": 85,
            "congestion_level": "Low",
            "weather_condition": "Clear",
        },
    )
    assert r.status_code == 422


def test_predict_eta_changes_with_congestion(require_model: None) -> None:
    base = {
        "train_id": 12301,
        "current_station": "PNBE",
        "next_station": "ARA",
        "current_delay_minutes": 2.0,
        "current_speed_kmph": 85.0,
        "congestion_level": "Low",
        "weather_condition": "Clear",
    }
    r1 = client.post("/api/v1/predict", json=base)
    r2 = client.post(
        "/api/v1/predict",
        json={**base, "congestion_level": "High", "current_delay_minutes": 15.0},
    )
    assert r1.status_code == 200 and r2.status_code == 200
    assert (
        r2.json()["predicted_delay_minutes"] > r1.json()["predicted_delay_minutes"]
        or r2.json()["predicted_eta_minutes_from_now"]
        > r1.json()["predicted_eta_minutes_from_now"]
    )


def test_route_segment_updates_with_position(require_model: None) -> None:
    from app.services.forecast_service import simulator_update_to_state

    state_a = simulator_update_to_state(
        {
            "train_id": 12301,
            "current_station": "PNBE",
            "next_station": "ARA",
            "current_delay_minutes": 0,
            "speed": 85,
        }
    )
    state_b = simulator_update_to_state(
        {
            "train_id": 12301,
            "current_station": "CNB",
            "next_station": "NDLS",
            "current_delay_minutes": 0,
            "speed": 85,
        }
    )
    assert state_a.remaining_scheduled_minutes != state_b.remaining_scheduled_minutes
