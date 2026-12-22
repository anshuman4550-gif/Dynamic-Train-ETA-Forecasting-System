"""Forecast service — builds train state and runs ML prediction."""

from __future__ import annotations

import logging
import sys

import pandas as pd

from app.core.config import settings
from app.ml.predictor import get_eta_engine
from app.services.route_forecast_service import get_upcoming_station_forecasts
from app.services.metadata_service import (
    TrainNotFoundError,
    get_route_segment,
    get_route_segment_for_pair,
    get_train_detail,
)
from app.services.state_store import train_state_store

logger = logging.getLogger(__name__)

if str(settings.repo_root) not in sys.path:
    sys.path.insert(0, str(settings.repo_root))

from ml.services.feature_builder import TrainState, validate_train_state

_section_stats_cache: dict[tuple[int, str, str], dict] | None = None


def _load_section_stats() -> dict[tuple[int, str, str], dict]:
    """Load historical section averages from processed training data if available."""
    global _section_stats_cache
    if _section_stats_cache is not None:
        return _section_stats_cache

    path = settings.data_processed_path / "eta_training_ready.csv"
    _section_stats_cache = {}
    if not path.exists():
        return _section_stats_cache

    df = pd.read_csv(path)
    grouped = df.groupby(["train_number", "current_station", "next_station"]).agg(
        historical_section_delay_minutes=("historical_section_delay_minutes", "mean"),
        station_dwell_minutes=("station_dwell_minutes", "mean"),
    )
    for (tn, cur, nxt), row in grouped.iterrows():
        _section_stats_cache[(int(tn), str(cur), str(nxt))] = {
            "historical_section_delay_minutes": float(row["historical_section_delay_minutes"]),
            "station_dwell_minutes": float(row["station_dwell_minutes"]),
        }
    return _section_stats_cache


def build_train_state(train_id: int, overrides: dict | None = None) -> TrainState:
    """Build TrainState from stored state, or route defaults from metadata."""
    overrides = overrides or {}
    stored = train_state_store.get_state(train_id)

    if stored:
        data = {**stored, **overrides, "train_id": train_id}
    else:
        segment = get_route_segment(train_id)
        stats = _load_section_stats().get(
            (train_id, segment["current_station"], segment["next_station"]),
            {},
        )
        data = {
            "train_id": train_id,
            "current_station": segment["current_station"],
            "next_station": segment["next_station"],
            "current_delay_minutes": 0.0,
            "current_speed_kmph": 85.0,
            "distance_to_next_station_km": segment["distance_to_next_station_km"],
            "historical_section_delay_minutes": stats.get(
                "historical_section_delay_minutes", 3.0
            ),
            "station_dwell_minutes": stats.get("station_dwell_minutes", 4.0),
            "congestion_level": "Low",
            "weather_condition": "Clear",
            "speed_restriction": 0,
            "unscheduled_stop": 0,
            "preceding_train_delay_minutes": 0.0,
            "remaining_scheduled_minutes": segment["remaining_scheduled_minutes"],
            **overrides,
        }

    return TrainState(
        train_id=int(data["train_id"]),
        current_station=str(data["current_station"]),
        next_station=str(data["next_station"]),
        current_delay_minutes=float(data["current_delay_minutes"]),
        current_speed_kmph=float(data["current_speed_kmph"]),
        distance_to_next_station_km=float(data["distance_to_next_station_km"]),
        historical_section_delay_minutes=float(data["historical_section_delay_minutes"]),
        station_dwell_minutes=float(data["station_dwell_minutes"]),
        congestion_level=str(data["congestion_level"]),
        weather_condition=str(data["weather_condition"]),
        speed_restriction=int(data["speed_restriction"]),
        unscheduled_stop=int(data["unscheduled_stop"]),
        preceding_train_delay_minutes=float(data["preceding_train_delay_minutes"]),
        remaining_scheduled_minutes=float(data["remaining_scheduled_minutes"]),
    )


def simulator_update_to_state(update: dict) -> TrainState:
    """Convert simulator TrainStateUpdate dict to TrainState for ML inference."""
    train_id = int(update["train_id"])
    current_station = str(update["current_station"])
    next_station = str(update["next_station"])
    segment = get_route_segment_for_pair(train_id, current_station, next_station)
    stats = _load_section_stats().get(
        (train_id, current_station, next_station),
        {},
    )

    stored = train_state_store.get_state(train_id) or {}

    if update.get("event_type") == "speed_restriction":
        speed_restriction = 1
    elif "speed_restriction" in update:
        speed_restriction = int(update["speed_restriction"])
    else:
        speed_restriction = int(stored.get("speed_restriction", 0))

    if update.get("event_type") == "unscheduled_stop":
        unscheduled_stop = 1
    elif "unscheduled_stop" in update:
        unscheduled_stop = int(update["unscheduled_stop"])
    else:
        unscheduled_stop = int(stored.get("unscheduled_stop", 0))

    state_dict = {
        "train_id": train_id,
        "current_station": current_station,
        "next_station": next_station,
        "current_delay_minutes": float(update.get("current_delay_minutes", 0)),
        "current_speed_kmph": float(update.get("speed", update.get("current_speed_kmph", 85))),
        "distance_to_next_station_km": float(
            update.get("distance_to_next_station_km", segment["distance_to_next_station_km"])
        ),
        "historical_section_delay_minutes": float(
            update.get(
                "historical_section_delay_minutes",
                stats.get("historical_section_delay_minutes", 3.0),
            )
        ),
        "station_dwell_minutes": float(
            update.get("station_dwell_minutes", stats.get("station_dwell_minutes", 4.0))
        ),
        "congestion_level": str(update.get("congestion_level", "Low")),
        "weather_condition": str(update.get("weather_condition", "Clear")),
        "speed_restriction": speed_restriction,
        "unscheduled_stop": unscheduled_stop,
        "preceding_train_delay_minutes": float(
            update.get("preceding_train_delay_minutes", 0)
        ),
        "remaining_scheduled_minutes": float(
            update.get("remaining_scheduled_minutes", segment["remaining_scheduled_minutes"])
        ),
    }
    train_state_store.set_state(train_id, state_dict)
    return TrainState(**state_dict)


def predict_from_state_dict(state_dict: dict) -> dict:
    """Run ML prediction from a validated state dictionary."""
    train_id = int(state_dict["train_id"])
    get_train_detail(train_id)

    segment = get_route_segment_for_pair(
        train_id,
        str(state_dict["current_station"]),
        str(state_dict["next_station"]),
    )
    stats = _load_section_stats().get(
        (train_id, segment["current_station"], segment["next_station"]),
        {},
    )

    merged = {
        "train_id": train_id,
        "current_station": str(state_dict["current_station"]),
        "next_station": str(state_dict["next_station"]),
        "current_delay_minutes": float(state_dict.get("current_delay_minutes", 0)),
        "current_speed_kmph": float(state_dict.get("current_speed_kmph", 85)),
        "distance_to_next_station_km": float(
            state_dict.get("distance_to_next_station_km", segment["distance_to_next_station_km"])
        ),
        "historical_section_delay_minutes": float(
            state_dict.get(
                "historical_section_delay_minutes",
                stats.get("historical_section_delay_minutes", 3.0),
            )
        ),
        "station_dwell_minutes": float(
            state_dict.get("station_dwell_minutes", stats.get("station_dwell_minutes", 4.0))
        ),
        "congestion_level": str(state_dict.get("congestion_level", "Low")),
        "weather_condition": str(state_dict.get("weather_condition", "Clear")),
        "speed_restriction": int(state_dict.get("speed_restriction", 0)),
        "unscheduled_stop": int(state_dict.get("unscheduled_stop", 0)),
        "preceding_train_delay_minutes": float(
            state_dict.get("preceding_train_delay_minutes", 0)
        ),
        "remaining_scheduled_minutes": float(
            state_dict.get("remaining_scheduled_minutes", segment["remaining_scheduled_minutes"])
        ),
    }

    state = TrainState(**merged)
    validate_train_state(state)
    engine = get_eta_engine()
    result = engine.predict(state)
    train_state_store.set_state(train_id, merged)

    factors = [
        {"factor": "current_delay_minutes", "value": str(state.current_delay_minutes), "impact": "model input"},
        {"factor": "congestion_level", "value": state.congestion_level, "impact": "model input"},
        {"factor": "weather_condition", "value": state.weather_condition, "impact": "model input"},
        {"factor": "current_speed_kmph", "value": str(state.current_speed_kmph), "impact": "model input"},
        {"factor": "remaining_scheduled_minutes", "value": str(state.remaining_scheduled_minutes), "impact": "model input"},
        {"factor": "distance_to_next_station_km", "value": str(state.distance_to_next_station_km), "impact": "model input"},
    ]

    out = result.to_dict()
    out["contributing_factors"] = factors
    out["current_delay_minutes"] = state.current_delay_minutes
    out["congestion_level"] = state.congestion_level
    out["weather_condition"] = state.weather_condition
    out["eta_formula"] = "remaining_scheduled_minutes + predicted_future_delay"
    out["upcoming_stations"] = get_upcoming_station_forecasts(state)
    return out


def get_forecast(train_id: int) -> dict:
    """Run ETA prediction for train."""
    get_train_detail(train_id)  # validate exists
    state = build_train_state(train_id)
    engine = get_eta_engine()
    result = engine.predict(state)
    return result.to_dict()


def get_forecast_with_factors(train_id: int) -> dict:
    """Forecast plus explainability factors (model inputs, not causal claims)."""
    get_train_detail(train_id)
    state = build_train_state(train_id)
    engine = get_eta_engine()
    result = engine.predict(state)

    factors = [
        {"factor": "current_delay_minutes", "value": str(state.current_delay_minutes), "impact": "model input"},
        {"factor": "congestion_level", "value": state.congestion_level, "impact": "model input"},
        {"factor": "weather_condition", "value": state.weather_condition, "impact": "model input"},
        {"factor": "historical_section_delay_minutes", "value": str(state.historical_section_delay_minutes), "impact": "model input"},
        {"factor": "remaining_scheduled_minutes", "value": str(state.remaining_scheduled_minutes), "impact": "model input"},
        {"factor": "current_speed_kmph", "value": str(state.current_speed_kmph), "impact": "model input"},
    ]

    out = result.to_dict()
    out["contributing_factors"] = factors
    out["current_delay_minutes"] = state.current_delay_minutes
    out["congestion_level"] = state.congestion_level
    out["weather_condition"] = state.weather_condition
    return out
