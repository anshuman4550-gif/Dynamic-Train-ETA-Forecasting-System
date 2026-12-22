"""Data quality checks for SIH26028 synthetic package."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from ml.preprocessing.paths import (
    ETA_TRAINING_SYNTHETIC_PATH,
    IR_TRAIN_PATH,
    RAW_DATA_DIR,
    REALTIME_SIMULATION_PATH,
    SCHEDULES_JSON_PATH,
    STATIONS_JSON_PATH,
    SYNTHETIC_DISCLAIMER,
    TRAINS_JSON_PATH,
)


@dataclass
class QualityIssue:
    severity: str  # info, warning, error
    dataset: str
    check: str
    count: int
    message: str
    action_taken: str


@dataclass
class QualityReport:
    generated_at: str
    disclaimer: str
    issues: list[QualityIssue]
    summary: dict[str, Any]


def _load_json_df(path: Path) -> pd.DataFrame:
    with path.open(encoding="utf-8") as f:
        return pd.DataFrame(json.load(f))


def run_quality_checks() -> QualityReport:
    issues: list[QualityIssue] = []

    trains = _load_json_df(TRAINS_JSON_PATH)
    stations = _load_json_df(STATIONS_JSON_PATH)
    schedules = _load_json_df(SCHEDULES_JSON_PATH)
    eta = pd.read_csv(ETA_TRAINING_SYNTHETIC_PATH)
    ir_train = pd.read_csv(IR_TRAIN_PATH)
    realtime = pd.read_csv(REALTIME_SIMULATION_PATH)

    valid_trains = set(trains["train_number"])
    valid_stations = set(stations["station_code"])

    # ir_train train IDs not in trains.json
    extra_trains = set(ir_train["train_number"]) - valid_trains
    if extra_trains:
        count = int(ir_train["train_number"].isin(extra_trains).sum())
        issues.append(
            QualityIssue(
                severity="warning",
                dataset="ir_train.csv",
                check="invalid_train_id",
                count=count,
                message=f"Train numbers not in trains.json: {sorted(extra_trains)}",
                action_taken="Flagged only — raw records retained (not modified).",
            )
        )

    # eta train IDs — should all be valid
    eta_bad_trains = set(eta["train_number"]) - valid_trains
    if eta_bad_trains:
        issues.append(
            QualityIssue(
                severity="error",
                dataset="eta_training_synthetic.csv",
                check="invalid_train_id",
                count=len(eta_bad_trains),
                message=f"Invalid train numbers: {sorted(eta_bad_trains)}",
                action_taken="Flagged — investigate before modeling.",
            )
        )

    # Station codes in eta
    eta_stations = set(eta["current_station"]) | set(eta["next_station"])
    bad_eta_stations = eta_stations - valid_stations
    if bad_eta_stations:
        issues.append(
            QualityIssue(
                severity="error",
                dataset="eta_training_synthetic.csv",
                check="invalid_station_id",
                count=len(bad_eta_stations),
                message=f"Station codes not in stations.json: {sorted(bad_eta_stations)}",
                action_taken="Flagged only.",
            )
        )

    # Schedule station references
    bad_sched = set(schedules["station_code"]) - valid_stations
    if bad_sched:
        issues.append(
            QualityIssue(
                severity="error",
                dataset="schedules.json",
                check="invalid_station_id",
                count=len(bad_sched),
                message=f"Unknown station codes: {sorted(bad_sched)}",
                action_taken="Flagged only.",
            )
        )

    # Schedule sequence monotonicity
    seq_bad = 0
    for _, grp in schedules.groupby("train_number"):
        seq = grp.sort_values("station_sequence")["station_sequence"].tolist()
        if seq != list(range(1, len(seq) + 1)):
            seq_bad += 1
    if seq_bad:
        issues.append(
            QualityIssue(
                severity="warning",
                dataset="schedules.json",
                check="inconsistent_station_sequence",
                count=seq_bad,
                message="Trains with non-contiguous station_sequence values.",
                action_taken="Flagged only.",
            )
        )

    # Coordinates
    bad_lat = int(((stations["latitude"] < -90) | (stations["latitude"] > 90)).sum())
    bad_lon = int(((stations["longitude"] < -180) | (stations["longitude"] > 180)).sum())
    if bad_lat or bad_lon:
        issues.append(
            QualityIssue(
                severity="error",
                dataset="stations.json",
                check="invalid_coordinates",
                count=bad_lat + bad_lon,
                message="Stations with out-of-range latitude/longitude.",
                action_taken="Flagged only.",
            )
        )

    # Negative delays
    for ds, col, df in [
        ("eta_training_synthetic.csv", "current_delay_minutes", eta),
        ("eta_training_synthetic.csv", "future_delay_minutes", eta),
        ("realtime_simulation_sample.csv", "delay_minutes", realtime),
    ]:
        neg = int((df[col] < 0).sum())
        if neg:
            issues.append(
                QualityIssue(
                    severity="warning",
                    dataset=ds,
                    check="negative_delay",
                    count=neg,
                    message=f"Negative values in {col}.",
                    action_taken="Flagged only — early arrival may be valid in real data; none expected in synthetic.",
                )
            )

    # Speed checks
    for ds, col, df in [
        ("eta_training_synthetic.csv", "current_speed_kmph", eta),
        ("realtime_simulation_sample.csv", "speed", realtime),
    ]:
        bad = int((df[col] < 0).sum())
        if bad:
            issues.append(
                QualityIssue(
                    severity="error",
                    dataset=ds,
                    check="invalid_speed",
                    count=bad,
                    message=f"Negative speed in {col}.",
                    action_taken="Flagged only.",
                )
            )

    # Duplicates
    for ds, df in [
        ("ir_train.csv", ir_train),
        ("eta_training_synthetic.csv", eta),
        ("realtime_simulation_sample.csv", realtime),
    ]:
        dup = int(df.duplicated().sum())
        if dup:
            issues.append(
                QualityIssue(
                    severity="warning",
                    dataset=ds,
                    check="duplicate_rows",
                    count=dup,
                    message="Exact duplicate rows found.",
                    action_taken="Flagged only — raw data not modified.",
                )
            )

    # Missing values in eta (primary ML dataset)
    miss_cols = eta.columns[eta.isna().any()].tolist()
    if miss_cols:
        issues.append(
            QualityIssue(
                severity="warning",
                dataset="eta_training_synthetic.csv",
                check="missing_values",
                count=len(miss_cols),
                message=f"Columns with missing values: {miss_cols}",
                action_taken="No imputation applied in Phase 2.",
            )
        )

    # Leakage sanity: predicted_eta ≈ remaining + future_delay
    if {"predicted_eta_minutes_from_now", "remaining_scheduled_minutes", "future_delay_minutes"}.issubset(
        eta.columns
    ):
        approx = eta["remaining_scheduled_minutes"] + eta["future_delay_minutes"]
        mae = float((approx - eta["predicted_eta_minutes_from_now"]).abs().mean())
        issues.append(
            QualityIssue(
                severity="info",
                dataset="eta_training_synthetic.csv",
                check="target_leakage_risk",
                count=0,
                message=(
                    f"predicted_eta_minutes_from_now ≈ remaining_scheduled_minutes + "
                    f"future_delay_minutes (MAE={mae:.2f} min). Must be excluded from features."
                ),
                action_taken="Documented in feature_manifest.json and leakage.py.",
            )
        )

    summary = {
        "total_issues": len(issues),
        "errors": sum(1 for i in issues if i.severity == "error"),
        "warnings": sum(1 for i in issues if i.severity == "warning"),
        "info": sum(1 for i in issues if i.severity == "info"),
        "raw_data_modified": False,
    }

    return QualityReport(
        generated_at=datetime.now(timezone.utc).isoformat(),
        disclaimer=SYNTHETIC_DISCLAIMER,
        issues=issues,
        summary=summary,
    )


def save_quality_report(report: QualityReport, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(asdict(report), f, indent=2)
