"""Comprehensive dataset profiling for SIH26028 synthetic package."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from ml.preprocessing.paths import (
    ETA_TRAINING_SYNTHETIC_PATH,
    IR_DATA_DICT_PATH,
    IR_TEST_PATH,
    IR_TRAIN_PATH,
    PROCESSED_DATA_DIR,
    RAW_DATA_DIR,
    REALTIME_SIMULATION_PATH,
    SCHEDULES_JSON_PATH,
    STATIONS_JSON_PATH,
    SYNTHETIC_DISCLAIMER,
    TRAINS_JSON_PATH,
)


@dataclass
class ColumnProfile:
    name: str
    dtype: str
    missing_count: int
    missing_pct: float
    unique_count: int | None = None
    min_value: Any = None
    max_value: Any = None
    mean_value: float | None = None
    sample_values: list[Any] = field(default_factory=list)


@dataclass
class DatasetProfile:
    name: str
    filepath: str
    purpose: str
    data_class: str  # historical, schedule, simulated, metadata, target
    row_count: int
    column_count: int
    columns: list[str]
    duplicate_rows: int
    duplicate_pct: float
    column_profiles: list[ColumnProfile]
    notes: list[str] = field(default_factory=list)


@dataclass
class PackageProfile:
    generated_at: str
    disclaimer: str
    datasets: list[DatasetProfile]
    relationships: list[str]


DATASET_PURPOSES = {
    "ir_train.csv": (
        "Synthetic journey-level historical delay records for route-level ML experiments",
        "historical",
    ),
    "ir_test.csv": (
        "Synthetic feature-only test records (no target columns)",
        "historical",
    ),
    "ir_data_dictionary.csv": (
        "Schema and field descriptions for ir_train/ir_test columns",
        "metadata",
    ),
    "trains.json": ("Train metadata (number, name, type, source, destination)", "metadata"),
    "stations.json": (
        "Station metadata (code, name, coordinates, zone)",
        "metadata",
    ),
    "schedules.json": (
        "Timetable: train → station → sequence → scheduled arrival/departure",
        "schedule",
    ),
    "eta_training_synthetic.csv": (
        "Primary station-level ETA ML training dataset (synthetic)",
        "simulated",
    ),
    "realtime_simulation_sample.csv": (
        "Sample real-time event stream for dynamic ETA demo (synthetic)",
        "simulated",
    ),
}


def _profile_dataframe(
    df: pd.DataFrame,
    name: str,
    filepath: Path,
    purpose: str,
    data_class: str,
) -> DatasetProfile:
    row_count = len(df)
    dup = int(df.duplicated().sum())
    column_profiles: list[ColumnProfile] = []

    for col in df.columns:
        series = df[col]
        missing = int(series.isna().sum())
        missing_pct = round(100.0 * missing / row_count, 2) if row_count else 0.0
        cp = ColumnProfile(
            name=str(col),
            dtype=str(series.dtype),
            missing_count=missing,
            missing_pct=missing_pct,
            unique_count=int(series.nunique(dropna=True)),
            sample_values=series.dropna().head(3).tolist(),
        )
        if pd.api.types.is_numeric_dtype(series):
            s = series.dropna()
            if len(s):
                cp.min_value = float(s.min()) if pd.notna(s.min()) else None
                cp.max_value = float(s.max()) if pd.notna(s.max()) else None
                cp.mean_value = round(float(s.mean()), 4)
        column_profiles.append(cp)

    notes: list[str] = []
    if "train_number" in df.columns:
        notes.append(f"Unique train_number: {df['train_number'].nunique()}")
    if "train_id" in df.columns:
        notes.append(f"Unique train_id: {df['train_id'].nunique()}")
    station_cols = [c for c in df.columns if "station" in c.lower()]
    for sc in station_cols[:2]:
        notes.append(f"Unique {sc}: {df[sc].nunique()}")

    return DatasetProfile(
        name=name,
        filepath=str(filepath),
        purpose=purpose,
        data_class=data_class,
        row_count=row_count,
        column_count=len(df.columns),
        columns=[str(c) for c in df.columns],
        duplicate_rows=dup,
        duplicate_pct=round(100.0 * dup / row_count, 2) if row_count else 0.0,
        column_profiles=column_profiles,
        notes=notes,
    )


def _profile_json_list(
    data: list[dict[str, Any]],
    name: str,
    filepath: Path,
    purpose: str,
    data_class: str,
) -> DatasetProfile:
    df = pd.DataFrame(data)
    return _profile_dataframe(df, name, filepath, purpose, data_class)


def build_relationships() -> list[str]:
    return [
        "trains.json (10 trains) → metadata joined on train_number",
        "stations.json (20 stations) → metadata joined on station_code",
        "schedules.json (80 rows) → timetable: train_number + station_code + station_sequence + arrival/departure times",
        "ir_train.csv → journey-level historical features + future_delay_minutes target (20,000 journeys)",
        "ir_test.csv → same features as ir_train without target columns (2,000 journeys)",
        "eta_training_synthetic.csv → station-level ETA records linking current_station → next_station with delay/ETA targets (30,000 rows)",
        "realtime_simulation_sample.csv → timestamped events for trains 12301–12801 with GPS, speed, delay, event_type",
        "Relationship chain: trains.json + stations.json + schedules.json define route structure; eta_training_synthetic.csv simulates en-route state at each station hop; realtime_simulation_sample.csv simulates live updates",
    ]


def profile_synthetic_package() -> PackageProfile:
    datasets: list[DatasetProfile] = []

    file_map: list[tuple[Path, str]] = [
        (IR_TRAIN_PATH, "ir_train.csv"),
        (IR_TEST_PATH, "ir_test.csv"),
        (IR_DATA_DICT_PATH, "ir_data_dictionary.csv"),
        (TRAINS_JSON_PATH, "trains.json"),
        (STATIONS_JSON_PATH, "stations.json"),
        (SCHEDULES_JSON_PATH, "schedules.json"),
        (ETA_TRAINING_SYNTHETIC_PATH, "eta_training_synthetic.csv"),
        (REALTIME_SIMULATION_PATH, "realtime_simulation_sample.csv"),
    ]

    for path, name in file_map:
        purpose, data_class = DATASET_PURPOSES[name]
        if path.suffix == ".json":
            with path.open(encoding="utf-8") as f:
                data = json.load(f)
            datasets.append(_profile_json_list(data, name, path, purpose, data_class))
        else:
            df = pd.read_csv(path, low_memory=False)
            datasets.append(_profile_dataframe(df, name, path, purpose, data_class))

    return PackageProfile(
        generated_at=datetime.now(timezone.utc).isoformat(),
        disclaimer=SYNTHETIC_DISCLAIMER,
        datasets=datasets,
        relationships=build_relationships(),
    )


def save_profile_report(profile: PackageProfile, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(asdict(profile), f, indent=2, default=str)
