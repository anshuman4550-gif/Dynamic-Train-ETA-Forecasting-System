"""Tests for WebSocket realtime endpoint."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


@pytest.fixture
def require_model() -> None:
    from app.ml.predictor import is_model_loaded

    if not is_model_loaded():
        pytest.skip("XGBoost model not available")


def _recv_connection(ws) -> dict:
    data = ws.receive_json()
    assert data["type"] == "connection"
    return data


def test_websocket_subscribe(require_model: None) -> None:
    with client.websocket_connect("/api/v1/realtime") as ws:
        _recv_connection(ws)
        ws.send_json({"action": "subscribe", "train_id": 12301})
        data = ws.receive_json()
        assert data["type"] == "eta_update"
        assert data["train_id"] == 12301
        assert data["predicted_eta_minutes_from_now"] > 0
        assert len(data["upcoming_stations"]) > 0
        assert "SIMULATED" in data["data_source"]


def test_websocket_state_update(require_model: None) -> None:
    with client.websocket_connect("/api/v1/realtime") as ws:
        _recv_connection(ws)
        ws.send_json(
            {
                "action": "state_update",
                "state": {
                    "train_id": 12301,
                    "current_station": "PNBE",
                    "next_station": "ARA",
                    "current_delay_minutes": 12.0,
                    "current_speed_kmph": 70.0,
                },
            }
        )
        data = ws.receive_json()
        assert data["type"] == "eta_update"
        assert data["current_delay_minutes"] == 12.0


def test_websocket_invalid_message() -> None:
    with client.websocket_connect("/api/v1/realtime") as ws:
        _recv_connection(ws)
        ws.send_text("not-json")
        data = ws.receive_json()
        assert data["type"] == "error"
        assert data["message"] == "Invalid message."


def test_websocket_subscribe_unknown_train() -> None:
    with client.websocket_connect("/api/v1/realtime") as ws:
        _recv_connection(ws)
        ws.send_json({"action": "subscribe", "train_id": 99999})
        data = ws.receive_json()
        assert data["type"] == "error"
        assert data["message"] == "Train not found."
