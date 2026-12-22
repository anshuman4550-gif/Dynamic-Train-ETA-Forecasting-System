"""Baseline ETA evaluation metrics and reporting."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from ml.baseline.baseline_eta import (
    get_all_baselines,
    predict_eta_minutes_from_now,
)
from ml.preprocessing.paths import (
    ETA_TRAINING_READY_PATH,
    ETA_TRAINING_SYNTHETIC_PATH,
    REPO_ROOT,
)

EVALUATION_DIR = REPO_ROOT / "ml" / "evaluation"
BASELINE_RESULTS_PATH = EVALUATION_DIR / "baseline_results.json"

# Hold out last 2 train numbers (sorted) — no timestamp available in dataset
DEFAULT_TEST_TRAINS = [12701, 12801]


@dataclass
class BaselineMetrics:
    name: str
    description: str
    delay_mae_minutes: float
    delay_rmse_minutes: float
    eta_mae_minutes: float
    eta_rmse_minutes: float
    parameters: dict[str, Any]


@dataclass
class EvaluationReport:
    generated_at: str
    disclaimer: str
    data_source: str
    split_method: str
    train_rows: int
    test_rows: int
    test_train_numbers: list[int]
    target_delay: str
    target_eta: str
    baselines: list[BaselineMetrics]


def _rmse(actual: np.ndarray, predicted: np.ndarray) -> float:
    return float(np.sqrt(np.mean((actual - predicted) ** 2)))


def _mae(actual: np.ndarray, predicted: np.ndarray) -> float:
    return float(np.mean(np.abs(actual - predicted)))


def load_evaluation_data(
    ready_path: Path | None = None,
    synthetic_path: Path | None = None,
) -> pd.DataFrame:
    """
    Load model-ready features/target plus actual ETA label from synthetic source.

    Rows are aligned by index (ready file is row-subset of synthetic with same order).
    """
    ready = pd.read_csv(ready_path or ETA_TRAINING_READY_PATH)
    synthetic = pd.read_csv(synthetic_path or ETA_TRAINING_SYNTHETIC_PATH)

    if len(ready) != len(synthetic):
        raise ValueError(
            f"Row count mismatch: ready={len(ready)} synthetic={len(synthetic)}"
        )

    df = ready.copy()
    df["actual_eta_minutes_from_now"] = synthetic["predicted_eta_minutes_from_now"].values
    return df


def split_by_train_number(
    df: pd.DataFrame,
    test_trains: list[int] | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Hold out entire trains for test to avoid train-level leakage."""
    test_ids = test_trains or DEFAULT_TEST_TRAINS
    test_mask = df["train_number"].isin(test_ids)
    return df[~test_mask].copy(), df[test_mask].copy()


def evaluate_baselines(
    train_df: pd.DataFrame,
    test_df: pd.DataFrame,
) -> list[BaselineMetrics]:
    """Evaluate all baselines on test split."""
    actual_delay = test_df["future_delay_minutes"].to_numpy(dtype=float)
    actual_eta = test_df["actual_eta_minutes_from_now"].to_numpy(dtype=float)

    descriptions = {
        "schedule_only": "ETA = remaining_scheduled_minutes; predicted future delay = 0",
        "current_delay": "ETA = remaining_scheduled_minutes + current_delay_minutes",
        "delay_historical_recovery": (
            "predicted future delay = alpha * current_delay + (1-alpha) * historical_section_delay"
        ),
    }

    results: list[BaselineMetrics] = []

    for baseline in get_all_baselines(train_df):
        pred_delay = baseline.predict_delay(test_df)
        pred_eta = predict_eta_minutes_from_now(test_df, pred_delay)

        params: dict[str, Any] = {}
        if hasattr(baseline, "alpha"):
            params["alpha"] = baseline.alpha

        results.append(
            BaselineMetrics(
                name=baseline.name,
                description=descriptions.get(baseline.name, ""),
                delay_mae_minutes=_mae(actual_delay, pred_delay),
                delay_rmse_minutes=_rmse(actual_delay, pred_delay),
                eta_mae_minutes=_mae(actual_eta, pred_eta),
                eta_rmse_minutes=_rmse(actual_eta, pred_eta),
                parameters=params,
            )
        )

    return results


def run_evaluation(
    test_trains: list[int] | None = None,
) -> EvaluationReport:
    """Run full baseline evaluation pipeline."""
    df = load_evaluation_data()
    train_df, test_df = split_by_train_number(df, test_trains)

    baselines = evaluate_baselines(train_df, test_df)

    return EvaluationReport(
        generated_at=datetime.now(timezone.utc).isoformat(),
        disclaimer="SYNTHETIC data — NOT official Indian Railways operational data.",
        data_source=str(ETA_TRAINING_READY_PATH),
        split_method=(
            "Train-number holdout (no timestamp in dataset). "
            f"Test trains: {test_trains or DEFAULT_TEST_TRAINS}"
        ),
        train_rows=len(train_df),
        test_rows=len(test_df),
        test_train_numbers=list(test_trains or DEFAULT_TEST_TRAINS),
        target_delay="future_delay_minutes",
        target_eta="actual_eta_minutes_from_now (from synthetic label column)",
        baselines=baselines,
    )


def save_results(report: EvaluationReport, output_path: Path | None = None) -> Path:
    """Write baseline_results.json."""
    path = output_path or BASELINE_RESULTS_PATH
    path.parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "generated_at": report.generated_at,
        "disclaimer": report.disclaimer,
        "split_method": report.split_method,
        "train_rows": report.train_rows,
        "test_rows": report.test_rows,
        "test_train_numbers": report.test_train_numbers,
        **{
            b.name: {
                "description": b.description,
                "delay_mae_minutes": round(b.delay_mae_minutes, 4),
                "delay_rmse_minutes": round(b.delay_rmse_minutes, 4),
                "eta_mae_minutes": round(b.eta_mae_minutes, 4),
                "eta_rmse_minutes": round(b.eta_rmse_minutes, 4),
                "parameters": b.parameters,
            }
            for b in report.baselines
        },
    }

    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    return path


def main() -> None:
    report = run_evaluation()
    path = save_results(report)
    print(f"Baseline evaluation saved to {path}")
    for b in report.baselines:
        print(
            f"  {b.name}: delay MAE={b.delay_mae_minutes:.4f} RMSE={b.delay_rmse_minutes:.4f} | "
            f"ETA MAE={b.eta_mae_minutes:.4f} RMSE={b.eta_rmse_minutes:.4f}"
        )


if __name__ == "__main__":
    main()
