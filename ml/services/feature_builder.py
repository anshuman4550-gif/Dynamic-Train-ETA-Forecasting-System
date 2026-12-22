"""
Build model input features from a live train state for XGBoost inference.

Enriches caller-provided state with timetable/metadata fields required by the model.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any

import pandas as pd

from ml.preprocessing.paths import SCHEDULES_JSON_PATH, STATIONS_JSON_PATH, TRAINS_JSON_PATH
from ml.training.feature_engineering import NUMERIC_FEATURES, CATEGORICAL_FEATURES

VALID_CONGESTION = {"Low", "Medium", "High"}
VALID_WEATHER = {"Clear", "Cloudy", "Fog", "Rain", "Heavy Rain"}


@dataclass
class TrainState:
    """Current train state at prediction time (caller-supplied fields)."""

    train_id: int
    current_station: str
    next_station: str
    current_delay_minutes: float
    current_speed_kmph: float
    distance_to_next_station_km: float
    historical_section_delay_minutes: float
    station_dwell_minutes: float
    congestion_level: str
    weather_condition: str
    speed_restriction: int
    unscheduled_stop: int
    preceding_train_delay_minutes: float
    remaining_scheduled_minutes: float
    # Optional — derived from timetable/metadata when omitted
    station_sequence: int | None = None
    historical_average_speed_kmph: float | None = None


@dataclass
class EnrichedTrainState(TrainState):
    """Train state after metadata/timetable enrichment."""

    train_type: str = ""
    railway_zone: str = ""
    train_number: int = 0  # alias of train_id for model compatibility


@lru_cache
def _load_trains() -> pd.DataFrame:
    return pd.DataFrame(json.loads(TRAINS_JSON_PATH.read_text(encoding="utf-8")))


@lru_cache
def _load_stations() -> pd.DataFrame:
    return pd.DataFrame(json.loads(STATIONS_JSON_PATH.read_text(encoding="utf-8")))


@lru_cache
def _load_schedules() -> pd.DataFrame:
    return pd.DataFrame(json.loads(SCHEDULES_JSON_PATH.read_text(encoding="utf-8")))


def validate_train_state(state: TrainState) -> None:
    """Raise ValueError for invalid inputs."""
    trains = _load_trains()
    stations = _load_stations()
    valid_trains = set(trains["train_number"])
    valid_stations = set(stations["station_code"])

    if state.train_id not in valid_trains:
        raise ValueError(f"Invalid train_id {state.train_id} — not found in trains.json")

    if state.current_station not in valid_stations:
        raise ValueError(f"Invalid current_station '{state.current_station}'")

    if state.next_station not in valid_stations:
        raise ValueError(f"Invalid next_station '{state.next_station}'")

    if state.current_speed_kmph < 0:
        raise ValueError("current_speed_kmph cannot be negative")

    if state.current_delay_minutes < 0:
        raise ValueError("current_delay_minutes cannot be negative")

    if state.remaining_scheduled_minutes <= 0:
        raise ValueError("remaining_scheduled_minutes must be positive")

    if state.congestion_level not in VALID_CONGESTION:
        raise ValueError(f"congestion_level must be one of {VALID_CONGESTION}")

    if state.weather_condition not in VALID_WEATHER:
        raise ValueError(f"weather_condition must be one of {VALID_WEATHER}")

    if state.speed_restriction not in (0, 1):
        raise ValueError("speed_restriction must be 0 or 1")

    if state.unscheduled_stop not in (0, 1):
        raise ValueError("unscheduled_stop must be 0 or 1")


def _lookup_station_sequence(train_id: int, current_station: str) -> int:
    schedules = _load_schedules()
    match = schedules[
        (schedules["train_number"] == train_id)
        & (schedules["station_code"] == current_station)
    ]
    if match.empty:
        raise ValueError(
            f"No schedule entry for train {train_id} at station {current_station}"
        )
    return int(match.iloc[0]["station_sequence"])


def enrich_train_state(state: TrainState) -> EnrichedTrainState:
    """Add metadata and timetable fields needed by the ML model."""
    validate_train_state(state)

    trains = _load_trains()
    stations = _load_stations()

    train_row = trains[trains["train_number"] == state.train_id].iloc[0]
    station_row = stations[stations["station_code"] == state.current_station].iloc[0]

    station_sequence = state.station_sequence
    if station_sequence is None:
        station_sequence = _lookup_station_sequence(state.train_id, state.current_station)

    hist_speed = state.historical_average_speed_kmph
    if hist_speed is None:
        # Use current speed as operational proxy when historical section speed unknown
        hist_speed = state.current_speed_kmph

    return EnrichedTrainState(
        train_id=state.train_id,
        current_station=state.current_station,
        next_station=state.next_station,
        current_delay_minutes=state.current_delay_minutes,
        current_speed_kmph=state.current_speed_kmph,
        distance_to_next_station_km=state.distance_to_next_station_km,
        historical_section_delay_minutes=state.historical_section_delay_minutes,
        station_dwell_minutes=state.station_dwell_minutes,
        congestion_level=state.congestion_level,
        weather_condition=state.weather_condition,
        speed_restriction=state.speed_restriction,
        unscheduled_stop=state.unscheduled_stop,
        preceding_train_delay_minutes=state.preceding_train_delay_minutes,
        remaining_scheduled_minutes=state.remaining_scheduled_minutes,
        station_sequence=station_sequence,
        historical_average_speed_kmph=hist_speed,
        train_type=str(train_row["train_type"]),
        railway_zone=str(station_row["railway_zone"]),
        train_number=state.train_id,
    )


def enriched_state_to_dataframe(state: EnrichedTrainState) -> pd.DataFrame:
    """Convert enriched state to single-row DataFrame for feature engineering."""
    return pd.DataFrame(
        [
            {
                "train_number": state.train_number,
                "current_station": state.current_station,
                "next_station": state.next_station,
                "station_sequence": state.station_sequence,
                "current_delay_minutes": state.current_delay_minutes,
                "current_speed_kmph": state.current_speed_kmph,
                "distance_to_next_station_km": state.distance_to_next_station_km,
                "historical_section_delay_minutes": state.historical_section_delay_minutes,
                "historical_average_speed_kmph": state.historical_average_speed_kmph,
                "station_dwell_minutes": state.station_dwell_minutes,
                "congestion_level": state.congestion_level,
                "weather_condition": state.weather_condition,
                "speed_restriction": state.speed_restriction,
                "unscheduled_stop": state.unscheduled_stop,
                "preceding_train_delay_minutes": state.preceding_train_delay_minutes,
                "remaining_scheduled_minutes": state.remaining_scheduled_minutes,
                "train_type": state.train_type,
                "railway_zone": state.railway_zone,
            }
        ]
    )


def build_inference_features(
    state: TrainState,
    model_feature_columns: list[str],
) -> pd.DataFrame:
    """
    Build aligned feature matrix for XGBoost inference.

    Returns single-row DataFrame with columns matching the trained model.
    """
    enriched = enrich_train_state(state)
    df = enriched_state_to_dataframe(enriched)

    numeric = df[NUMERIC_FEATURES].copy()
    categorical = pd.get_dummies(
        df[CATEGORICAL_FEATURES].astype(str),
        prefix=CATEGORICAL_FEATURES,
        dummy_na=False,
    )
    features = pd.concat([numeric, categorical], axis=1)
    return features.reindex(columns=model_feature_columns, fill_value=0)
