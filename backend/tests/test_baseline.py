"""Tests for baseline ETA evaluation."""

import json
from pathlib import Path

from ml.baseline.evaluate_baseline import (
    BASELINE_RESULTS_PATH,
    load_evaluation_data,
    run_evaluation,
    save_results,
    split_by_train_number,
)
from ml.preprocessing.paths import ETA_TRAINING_READY_PATH


def test_load_evaluation_data_aligned() -> None:
    if not ETA_TRAINING_READY_PATH.exists():
        return
    df = load_evaluation_data()
    assert len(df) == 30_000
    assert "actual_eta_minutes_from_now" in df.columns
    assert "future_delay_minutes" in df.columns


def test_split_by_train_number() -> None:
    df = load_evaluation_data()
    train, test = split_by_train_number(df)
    assert len(train) + len(test) == len(df)
    assert set(test["train_number"].unique()) == {12701, 12801}


def test_run_evaluation_produces_results() -> None:
    if not ETA_TRAINING_READY_PATH.exists():
        return
    report = run_evaluation()
    assert len(report.baselines) == 3
    path = save_results(report, BASELINE_RESULTS_PATH)
    data = json.loads(path.read_text())
    assert "schedule_only" in data
    assert "current_delay" in data
    assert data["current_delay"]["delay_mae_minutes"] < data["schedule_only"]["delay_mae_minutes"]
