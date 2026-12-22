"""
Feature engineering for XGBoost ETA delay prediction.

All features must be available at prediction time — no target leakage.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd

from ml.baseline.evaluate_baseline import DEFAULT_TEST_TRAINS, load_evaluation_data
from ml.preprocessing.paths import REPO_ROOT, STATIONS_JSON_PATH, TRAINS_JSON_PATH

TARGET_COL = "future_delay_minutes"
ETA_LABEL_COL = "actual_eta_minutes_from_now"

# Numeric features — directly measurable or derived from history/schedule at prediction time
NUMERIC_FEATURES = [
    "station_sequence",  # Progress along route — known from timetable position
    "current_delay_minutes",  # Observed delay at current station
    "current_speed_kmph",  # Current operational speed (simulated/live)
    "distance_to_next_station_km",  # Route distance to next stop
    "historical_section_delay_minutes",  # Historical avg delay on this section
    "historical_average_speed_kmph",  # Historical avg speed on section
    "station_dwell_minutes",  # Expected/observed dwell at current station
    "speed_restriction",  # Active restriction flag (0/1)
    "unscheduled_stop",  # Unscheduled stop flag (0/1)
    "preceding_train_delay_minutes",  # Delay from preceding movement
    "remaining_scheduled_minutes",  # Scheduled time remaining — timetable context
]

# Categorical features — encoded via one-hot; all known at prediction time
CATEGORICAL_FEATURES = [
    "train_number",  # Train identity — metadata, not target-derived
    "current_station",  # Current location
    "next_station",  # Next stop on route
    "congestion_level",  # Operational congestion state
    "weather_condition",  # Weather category
    "train_type",  # From trains.json — train category metadata
    "railway_zone",  # From stations.json via current_station — zone metadata
]

# Explicitly excluded — documented in feature_manifest / leakage analysis
EXCLUDED_FEATURES = [
    "future_delay_minutes",
    "predicted_eta_minutes_from_now",
    "record_id",
    "train_name",
    "current_station_name",
    "next_station_name",
]


@dataclass
class FeatureSpec:
    """Documents the final ML feature set."""

    numeric_features: list[str] = field(default_factory=lambda: list(NUMERIC_FEATURES))
    categorical_features: list[str] = field(default_factory=lambda: list(CATEGORICAL_FEATURES))
    excluded_features: list[str] = field(default_factory=lambda: list(EXCLUDED_FEATURES))
    target: str = TARGET_COL
    rationale: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.rationale:
            self.rationale = {
                "station_sequence": "Route progress — available from timetable/GPS context.",
                "current_delay_minutes": "Core delay state at prediction moment.",
                "current_speed_kmph": "Operational speed affecting remaining travel time.",
                "distance_to_next_station_km": "Physical distance affects running time.",
                "historical_section_delay_minutes": "Historical pattern for this section.",
                "historical_average_speed_kmph": "Historical speed pattern for section.",
                "station_dwell_minutes": "Dwell affects departure and downstream ETA.",
                "speed_restriction": "Active operational constraint.",
                "unscheduled_stop": "Operational disruption indicator.",
                "preceding_train_delay_minutes": "Delay propagation from upstream.",
                "remaining_scheduled_minutes": "Schedule context — NOT the ETA outcome.",
                "train_number": "Train-specific behaviour (encoded categorically).",
                "current_station": "Location context for section-specific effects.",
                "next_station": "Destination stop — section identity.",
                "congestion_level": "Downstream congestion (simulated/operational).",
                "weather_condition": "External factor affecting running (simulated).",
                "train_type": "Train category metadata from trains.json.",
                "railway_zone": "Operating zone from stations.json.",
            }


FEATURE_SPEC = FeatureSpec()


def _load_metadata() -> tuple[pd.DataFrame, pd.DataFrame]:
    trains = pd.DataFrame(json.loads(TRAINS_JSON_PATH.read_text(encoding="utf-8")))
    stations = pd.DataFrame(json.loads(STATIONS_JSON_PATH.read_text(encoding="utf-8")))
    return trains[["train_number", "train_type"]], stations[["station_code", "railway_zone"]]


def enrich_with_metadata(df: pd.DataFrame) -> pd.DataFrame:
    """Join train_type and railway_zone from metadata JSON (not target-derived)."""
    trains, stations = _load_metadata()
    out = df.merge(trains, on="train_number", how="left")
    out = out.merge(
        stations,
        left_on="current_station",
        right_on="station_code",
        how="left",
    ).drop(columns=["station_code"])
    return out


def load_ml_dataset() -> pd.DataFrame:
    """Load evaluation dataset with metadata enrichment."""
    df = load_evaluation_data()
    return enrich_with_metadata(df)


def split_train_test(
    df: pd.DataFrame,
    test_trains: list[int] | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Train-number holdout — same split as baseline for fair comparison."""
    test_ids = test_trains or DEFAULT_TEST_TRAINS
    mask = df["train_number"].isin(test_ids)
    return df[~mask].copy(), df[mask].copy()


def build_feature_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """
    Build model input matrix with one-hot encoded categoricals.

    Fit/transform is stateless here — full column set defined by data categories.
    """
    cols = NUMERIC_FEATURES + CATEGORICAL_FEATURES
    missing = [c for c in cols if c not in df.columns]
    if missing:
        raise ValueError(f"Missing feature columns: {missing}")

    numeric = df[NUMERIC_FEATURES].copy()
    categorical = pd.get_dummies(
        df[CATEGORICAL_FEATURES].astype(str),
        prefix=CATEGORICAL_FEATURES,
        dummy_na=False,
    )
    return pd.concat([numeric, categorical], axis=1)


def get_feature_names(df: pd.DataFrame) -> list[str]:
    """Return column names after feature engineering."""
    return list(build_feature_matrix(df).columns)


def prepare_xy(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.Series]:
    """Return (X, y) for training or inference."""
    x = build_feature_matrix(df)
    y = df[TARGET_COL].astype(float)
    return x, y


def predict_eta_from_delay(
    df: pd.DataFrame,
    predicted_delay: pd.Series | Any,
) -> pd.Series:
    """ETA = remaining scheduled time + predicted future delay."""
    return df["remaining_scheduled_minutes"] + predicted_delay
