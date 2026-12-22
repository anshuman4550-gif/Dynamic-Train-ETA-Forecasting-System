"""Tests for multi-station route forecast service."""

from __future__ import annotations

import pytest

from app.services.forecast_service import simulator_update_to_state
from app.services.route_forecast_service import get_upcoming_station_forecasts
from app.services.state_store import train_state_store
from ml.services.feature_builder import TrainState


def _sample_state(**overrides) -> TrainState:
    base = TrainState(
        train_id=12301,
        current_station="PNBE",
        next_station="ARA",
        current_delay_minutes=0.0,
        current_speed_kmph=80.0,
        distance_to_next_station_km=90.0,
        historical_section_delay_minutes=3.0,
        station_dwell_minutes=4.0,
        congestion_level="Low",
        weather_condition="Clear",
        speed_restriction=0,
        unscheduled_stop=0,
        preceding_train_delay_minutes=2.0,
        remaining_scheduled_minutes=120.0,
    )
    for key, value in overrides.items():
        setattr(base, key, value)
    return base


@pytest.fixture(autouse=True)
def _clear_store() -> None:
    train_state_store.clear()
    yield
    train_state_store.clear()


def test_delay_propagation_across_stations() -> None:
    """Higher initial delay should produce higher propagated delay at downstream stops."""
    state_low = _sample_state(current_delay_minutes=0.0)
    state_high = _sample_state(current_delay_minutes=20.0)

    low_forecasts = get_upcoming_station_forecasts(state_low)
    high_forecasts = get_upcoming_station_forecasts(state_high)

    assert len(low_forecasts) >= 2
    assert len(high_forecasts) >= 2

    assert high_forecasts[1]["predicted_delay_minutes"] >= low_forecasts[1]["predicted_delay_minutes"]


def test_zero_delay_propagation() -> None:
    state = _sample_state(current_delay_minutes=0.0)
    forecasts = get_upcoming_station_forecasts(state)
    assert len(forecasts) >= 1
    for row in forecasts:
        assert row["predicted_delay_minutes"] >= 0


def test_invalid_station_raises() -> None:
    state = _sample_state(current_station="ZZZZ")
    with pytest.raises(ValueError, match="not found on route"):
        get_upcoming_station_forecasts(state)


def test_route_forecast_does_not_corrupt_engine_trend_state() -> None:
    from app.ml.predictor import get_eta_engine

    engine = get_eta_engine()
    engine.clear_history()
    state = _sample_state(current_delay_minutes=10.0)
    main = engine.predict(state)
    before = engine.get_last_forecast(12301)
    assert before is not None
    assert before.predicted_delay_minutes == main.predicted_delay_minutes

    get_upcoming_station_forecasts(state)

    after = engine.get_last_forecast(12301)
    assert after is not None
    assert after.predicted_delay_minutes == before.predicted_delay_minutes
    assert after.delay_trend == before.delay_trend


def test_speed_restriction_persisted_after_movement_tick() -> None:
    update1 = {
        "train_id": 12301,
        "current_station": "PNBE",
        "next_station": "ARA",
        "event_type": "speed_restriction",
        "current_delay_minutes": 5.0,
        "speed": 45.0,
    }
    state1 = simulator_update_to_state(update1)
    assert state1.speed_restriction == 1

    update2 = {
        "train_id": 12301,
        "current_station": "PNBE",
        "next_station": "ARA",
        "event_type": "movement",
        "current_delay_minutes": 5.0,
        "speed": 45.0,
    }
    state2 = simulator_update_to_state(update2)
    assert state2.speed_restriction == 1

    update3 = {
        "train_id": 12301,
        "current_station": "PNBE",
        "next_station": "ARA",
        "event_type": "movement",
        "current_delay_minutes": 5.0,
        "speed": 45.0,
        "speed_restriction": 0,
    }
    state3 = simulator_update_to_state(update3)
    assert state3.speed_restriction == 0
