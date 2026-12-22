"""Tests for eta_training_ready preparation."""

import json
from pathlib import Path

import pandas as pd
import pytest

from ml.preprocessing.eta_ready import prepare_eta_training_ready
from ml.preprocessing.leakage import FEATURE_COLUMNS, PRIMARY_TARGET
from ml.preprocessing.paths import ETA_TRAINING_READY_PATH, FEATURE_MANIFEST_PATH


def test_eta_training_ready_exists_after_prepare() -> None:
    if not Path("data/processed/eta_training_synthetic.csv").exists():
        pytest.skip("Synthetic data package not extracted")
    prepare_eta_training_ready()
    assert ETA_TRAINING_READY_PATH.exists()
    df = pd.read_csv(ETA_TRAINING_READY_PATH)
    assert len(df) == 30_000
    assert list(df.columns) == FEATURE_COLUMNS + [PRIMARY_TARGET]


def test_no_leakage_columns_in_ready() -> None:
    if not ETA_TRAINING_READY_PATH.exists():
        pytest.skip("Run prepare first")
    df = pd.read_csv(ETA_TRAINING_READY_PATH)
    assert "predicted_eta_minutes_from_now" not in df.columns
    assert "record_id" not in df.columns


def test_feature_manifest() -> None:
    if not FEATURE_MANIFEST_PATH.exists():
        pytest.skip("Run prepare first")
    manifest = json.loads(FEATURE_MANIFEST_PATH.read_text())
    assert manifest["target"] == PRIMARY_TARGET
    assert len(manifest["feature_columns"]) == 16
    assert manifest["rows_dropped"] == 0
