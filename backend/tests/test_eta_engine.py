"""Tests for the dynamic ETA prediction engine."""

from __future__ import annotations

import copy
from pathlib import Path

import pytest

from ml.services.eta_engine import DynamicEtaEngine, OperationalEvent
from ml.services.feature_builder import TrainState
from ml.training.train_xgboost import MODEL_PATH


def _sample_state(**overrides) -> TrainState:
    base = TrainState(
        train_id=12301,
        current_station="PNBE",
        next_station="ARA",
        current_delay_minutes=10.0,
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


@pytest.fixture
def engine() -> DynamicEtaEngine:
    if not MODEL_PATH.exists():
        pytest.skip("Trained model not available")
    eng = DynamicEtaEngine()
    eng.clear_history()
    return eng


def test_normal_state_produces_eta(engine: DynamicEtaEngine) -> None:
    result = engine.predict(_sample_state())
    assert result.predicted_eta_minutes_from_now > 0
    assert result.predicted_delay_minutes >= 0
    assert result.delay_trend == "initial"
    assert result.model_version == "xgboost_eta_v1"
    d = result.to_dict()
    assert set(d.keys()) == {
        "train_id",
        "current_station",
        "next_station",
        "predicted_eta_minutes_from_now",
        "predicted_delay_minutes",
        "delay_trend",
        "model_version",
    }


def test_increased_delay_changes_forecast(engine: DynamicEtaEngine) -> None:
    state1 = _sample_state(current_delay_minutes=5.0)
    state2 = _sample_state(current_delay_minutes=25.0)
    r1 = engine.predict(state1)
    r2 = engine.predict(state2)
    assert r2.predicted_delay_minutes != r1.predicted_delay_minutes
    assert r2.predicted_eta_minutes_from_now != r1.predicted_eta_minutes_from_now


def test_high_congestion_affects_forecast(engine: DynamicEtaEngine) -> None:
    engine.clear_history()
    low = engine.predict(_sample_state(congestion_level="Low"))
    engine.clear_history()
    high = engine.predict(_sample_state(congestion_level="High"))
    assert high.predicted_delay_minutes != low.predicted_delay_minutes or (
        high.predicted_eta_minutes_from_now != low.predicted_eta_minutes_from_now
    )


def test_speed_restriction_affects_forecast(engine: DynamicEtaEngine) -> None:
    engine.clear_history()
    normal = engine.predict(_sample_state(speed_restriction=0, current_speed_kmph=90.0))
    engine.clear_history()
    restricted_state = _sample_state(speed_restriction=0, current_speed_kmph=90.0)
    restricted, app = engine.predict_with_event(
        restricted_state,
        OperationalEvent.SPEED_RESTRICTION,
        {"current_speed_kmph": 45.0},
    )
    assert app.source == "simulated"
    assert app.changes.get("speed_restriction") == 1
    assert restricted.predicted_delay_minutes != normal.predicted_delay_minutes or (
        restricted.predicted_eta_minutes_from_now != normal.predicted_eta_minutes_from_now
    )


def test_congestion_cleared_produces_new_prediction(engine: DynamicEtaEngine) -> None:
    state = _sample_state(congestion_level="Low")
    congested, _ = engine.predict_with_event(state, OperationalEvent.CONGESTION)
    cleared, app = engine.predict_with_event(
        _sample_state(congestion_level="High"),
        OperationalEvent.CONGESTION_CLEARED,
    )
    assert app.changes["congestion_level"] == "Low"
    assert cleared.predicted_delay_minutes != congested.predicted_delay_minutes or (
        cleared.predicted_eta_minutes_from_now != congested.predicted_eta_minutes_from_now
    )


def test_dynamic_updates_change_trend(engine: DynamicEtaEngine) -> None:
    engine.clear_history()
    s1 = _sample_state(current_delay_minutes=10.0, congestion_level="Low")
    s2 = _sample_state(current_delay_minutes=18.0, congestion_level="High", current_speed_kmph=65.0)
    s3 = _sample_state(current_delay_minutes=14.0, congestion_level="Low", current_speed_kmph=85.0)

    r1 = engine.predict(s1)
    r2 = engine.predict(s2)
    r3 = engine.predict(s3)

    assert r1.delay_trend == "initial"
    assert r2.delay_trend in {"increasing", "decreasing", "stable"}
    assert r3.delay_trend in {"increasing", "decreasing", "stable"}
    assert r1.predicted_eta_minutes_from_now != r2.predicted_eta_minutes_from_now


def test_predict_without_history_does_not_update_trend_state(engine: DynamicEtaEngine) -> None:
    engine.clear_history()
    state = _sample_state(current_delay_minutes=8.0)
    first = engine.predict(state, update_history=True)
    assert first.delay_trend == "initial"

    segment_state = _sample_state(
        current_station="ARA",
        next_station="BXR",
        current_delay_minutes=15.0,
    )
    engine.predict(segment_state, update_history=False)

    second = engine.predict(_sample_state(current_delay_minutes=12.0), update_history=True)
    assert second.delay_trend != "initial"
    last = engine.get_last_forecast(12301)
    assert last is not None
    assert last.predicted_delay_minutes == second.predicted_delay_minutes


def test_invalid_input_rejected(engine: DynamicEtaEngine) -> None:
    with pytest.raises(ValueError, match="Invalid train_id"):
        engine.predict(_sample_state(train_id=99999))

    with pytest.raises(ValueError, match="cannot be negative"):
        engine.predict(_sample_state(current_speed_kmph=-5.0))

    with pytest.raises(ValueError, match="congestion_level"):
        engine.predict(_sample_state(congestion_level="Extreme"))

    with pytest.raises(ValueError, match="weather_condition"):
        engine.predict_with_event(
            _sample_state(),
            OperationalEvent.WEATHER_CHANGE,
            {},
        )
