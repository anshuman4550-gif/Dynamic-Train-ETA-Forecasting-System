"""Prepare leakage-safe model-ready dataset from eta_training_synthetic.csv."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

import pandas as pd

from ml.preprocessing.leakage import (
    FEATURE_COLUMNS,
    LEAKAGE_REPORT,
    PRIMARY_TARGET,
)
from ml.preprocessing.paths import (
    ETA_TRAINING_READY_PATH,
    ETA_TRAINING_SYNTHETIC_PATH,
    FEATURE_MANIFEST_PATH,
)


def prepare_eta_training_ready(
    source_path: Path | None = None,
    output_path: Path | None = None,
) -> tuple[pd.DataFrame, dict]:
    """
    Build model-ready dataset from synthetic ETA training CSV.

    Does not modify source file. Writes output to data/processed/.
    """
    source = source_path or ETA_TRAINING_SYNTHETIC_PATH
    output = output_path or ETA_TRAINING_READY_PATH

    df = pd.read_csv(source)

    missing_features = [c for c in FEATURE_COLUMNS if c not in df.columns]
    if missing_features:
        raise ValueError(f"Source missing required feature columns: {missing_features}")

    if PRIMARY_TARGET not in df.columns:
        raise ValueError(f"Source missing target column: {PRIMARY_TARGET}")

    # Select features + target only — no silent column invention
    ready = df[FEATURE_COLUMNS + [PRIMARY_TARGET]].copy()

    # Document rows with any missing feature/target values (do not impute)
    incomplete_mask = ready.isna().any(axis=1)
    incomplete_count = int(incomplete_mask.sum())

    manifest = {
        "source_file": str(source),
        "output_file": str(output),
        "disclaimer": "SYNTHETIC data — not official Indian Railways operational data.",
        "row_count_input": len(df),
        "row_count_output": len(ready),
        "rows_with_missing_values": incomplete_count,
        "feature_columns": FEATURE_COLUMNS,
        "target": PRIMARY_TARGET,
        "excluded_columns": LEAKAGE_REPORT.excluded_columns,
        "exclusion_reasons": LEAKAGE_REPORT.exclusion_reasons,
        "categorical_features": ["current_station", "next_station", "congestion_level", "weather_condition"],
        "numeric_features": [
            c for c in FEATURE_COLUMNS
            if c not in {"current_station", "next_station", "congestion_level", "weather_condition"}
        ],
        "imputation_applied": False,
        "rows_dropped": 0,
        "notes": [
            "All rows retained even if incomplete — Phase 3 may apply encoding/imputation with documented policy.",
            "predicted_eta_minutes_from_now excluded due to target leakage.",
        ],
    }

    output.parent.mkdir(parents=True, exist_ok=True)
    ready.to_csv(output, index=False)

    FEATURE_MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    with FEATURE_MANIFEST_PATH.open("w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    return ready, manifest
