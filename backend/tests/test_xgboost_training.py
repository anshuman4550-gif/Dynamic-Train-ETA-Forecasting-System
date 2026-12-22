"""Tests for XGBoost training pipeline."""

import json
from pathlib import Path

import pytest

from ml.training.feature_engineering import (
    FEATURE_SPEC,
    TARGET_COL,
    load_ml_dataset,
    prepare_xy,
    split_train_test,
)
from ml.training.train_xgboost import (
    METADATA_PATH,
    MODEL_PATH,
    MODEL_RESULTS_PATH,
    train_model,
)


def test_feature_spec_no_leakage_columns() -> None:
    assert TARGET_COL in FEATURE_SPEC.excluded_features
    assert "predicted_eta_minutes_from_now" in FEATURE_SPEC.excluded_features


def test_prepare_xy_shape() -> None:
    df = load_ml_dataset()
    train_df, test_df = split_train_test(df)
    x_train, y_train = prepare_xy(train_df)
    assert len(x_train) == len(y_train)
    assert TARGET_COL not in x_train.columns
    assert "predicted_eta_minutes_from_now" not in x_train.columns


def test_train_model_creates_artifacts() -> None:
    if not Path("data/processed/eta_training_ready.csv").exists():
        pytest.skip("Training data missing")
    result = train_model()
    assert MODEL_PATH.exists()
    assert METADATA_PATH.exists()
    assert result.metrics.delay_mae > 0
    meta = json.loads(METADATA_PATH.read_text())
    assert meta["model_version"] == "xgboost_eta_v1"
    assert len(meta["feature_columns_after_encoding"]) > 0


def test_model_results_json() -> None:
    if not MODEL_RESULTS_PATH.exists():
        pytest.skip("Run training first")
    data = json.loads(MODEL_RESULTS_PATH.read_text())
    assert "xgboost" in data["comparison"]
    assert data["comparison"]["xgboost"]["delay_r2"] is not None
