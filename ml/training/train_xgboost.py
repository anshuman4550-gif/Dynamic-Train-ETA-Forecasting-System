"""Train XGBoost model for future delay prediction."""

from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from xgboost import XGBRegressor

from ml.baseline.baseline_eta import ScheduleOnlyBaseline, CurrentDelayBaseline
from ml.baseline.evaluate_baseline import BASELINE_RESULTS_PATH, DEFAULT_TEST_TRAINS
from ml.training.feature_engineering import (
    FEATURE_SPEC,
    TARGET_COL,
    load_ml_dataset,
    predict_eta_from_delay,
    prepare_xy,
    split_train_test,
)

logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parents[2]
MODELS_DIR = REPO_ROOT / "ml" / "models"
EVAL_DIR = REPO_ROOT / "ml" / "evaluation"
MODEL_PATH = MODELS_DIR / "xgboost_eta_v1.joblib"
METADATA_PATH = MODELS_DIR / "xgboost_eta_v1_metadata.json"
MODEL_RESULTS_PATH = EVAL_DIR / "model_results.json"

MODEL_VERSION = "xgboost_eta_v1"
DATASET_VERSION = "eta_training_ready_v1"

# Reasonable defaults — no extensive tuning in Phase 4
XGB_PARAMS = {
    "n_estimators": 200,
    "max_depth": 6,
    "learning_rate": 0.1,
    "subsample": 0.8,
    "colsample_bytree": 0.8,
    "random_state": 42,
    "n_jobs": -1,
    "objective": "reg:squarederror",
}


@dataclass
class ModelMetrics:
    delay_mae: float
    delay_rmse: float
    delay_r2: float
    eta_mae: float
    eta_rmse: float


@dataclass
class TrainingResult:
    model_path: Path
    metadata_path: Path
    metrics: ModelMetrics
    feature_names: list[str]
    train_rows: int
    test_rows: int


def _evaluate_predictions(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    df_test: pd.DataFrame,
) -> ModelMetrics:
    delay_mae = float(mean_absolute_error(y_true, y_pred))
    delay_rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    delay_r2 = float(r2_score(y_true, y_pred))

    eta_true = df_test["actual_eta_minutes_from_now"].to_numpy(dtype=float)
    eta_pred = predict_eta_from_delay(df_test, pd.Series(y_pred, index=df_test.index)).to_numpy(
        dtype=float
    )
    eta_mae = float(mean_absolute_error(eta_true, eta_pred))
    eta_rmse = float(np.sqrt(mean_squared_error(eta_true, eta_pred)))

    return ModelMetrics(
        delay_mae=delay_mae,
        delay_rmse=delay_rmse,
        delay_r2=delay_r2,
        eta_mae=eta_mae,
        eta_rmse=eta_rmse,
    )


def train_model(
    test_trains: list[int] | None = None,
) -> TrainingResult:
    """Train XGBoost on train split and evaluate on test split."""
    df = load_ml_dataset()
    train_df, test_df = split_train_test(df, test_trains)

    x_train, y_train = prepare_xy(train_df)
    x_test, y_test = prepare_xy(test_df)

    # Align columns — test may need same dummy columns as train
    x_test = x_test.reindex(columns=x_train.columns, fill_value=0)

    model = XGBRegressor(**XGB_PARAMS)
    model.fit(x_train, y_train)

    y_pred = model.predict(x_test)
    metrics = _evaluate_predictions(y_test.to_numpy(), y_pred, test_df)

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": model, "feature_columns": list(x_train.columns)}, MODEL_PATH)

    metadata = {
        "model_version": MODEL_VERSION,
        "model_type": "XGBRegressor",
        "training_date": datetime.now(timezone.utc).isoformat(),
        "target": TARGET_COL,
        "eta_formula": "remaining_scheduled_minutes + predicted_future_delay",
        "dataset_version": DATASET_VERSION,
        "data_source": "data/processed/eta_training_ready.csv",
        "disclaimer": "SYNTHETIC data — NOT official Indian Railways operational data.",
        "split_method": f"Train-number holdout; test_trains={test_trains or DEFAULT_TEST_TRAINS}",
        "train_rows": len(train_df),
        "test_rows": len(test_df),
        "numeric_features": FEATURE_SPEC.numeric_features,
        "categorical_features": FEATURE_SPEC.categorical_features,
        "excluded_features": FEATURE_SPEC.excluded_features,
        "feature_columns_after_encoding": list(x_train.columns),
        "n_features": len(x_train.columns),
        "hyperparameters": XGB_PARAMS,
        "metrics_test": asdict(metrics),
        "feature_rationale": FEATURE_SPEC.rationale,
    }
    METADATA_PATH.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    return TrainingResult(
        model_path=MODEL_PATH,
        metadata_path=METADATA_PATH,
        metrics=metrics,
        feature_names=list(x_train.columns),
        train_rows=len(train_df),
        test_rows=len(test_df),
    )


def _load_baseline_metrics() -> dict[str, Any]:
    if not BASELINE_RESULTS_PATH.exists():
        return {}
    return json.loads(BASELINE_RESULTS_PATH.read_text(encoding="utf-8"))


def save_model_results(result: TrainingResult) -> Path:
    """Write model_results.json comparing baselines and XGBoost."""
    baselines = _load_baseline_metrics()

    def _baseline_entry(key: str) -> dict[str, Any]:
        b = baselines.get(key, {})
        return {
            "delay_mae_minutes": b.get("delay_mae_minutes"),
            "delay_rmse_minutes": b.get("delay_rmse_minutes"),
            "eta_mae_minutes": b.get("eta_mae_minutes"),
            "eta_rmse_minutes": b.get("eta_rmse_minutes"),
            "delay_r2": None,
        }

    xgb_entry = {
        "delay_mae_minutes": round(result.metrics.delay_mae, 4),
        "delay_rmse_minutes": round(result.metrics.delay_rmse, 4),
        "delay_r2": round(result.metrics.delay_r2, 4),
        "eta_mae_minutes": round(result.metrics.eta_mae, 4),
        "eta_rmse_minutes": round(result.metrics.eta_rmse, 4),
    }

    current_mae = baselines.get("current_delay", {}).get("delay_mae_minutes")
    beats_baseline = (
        current_mae is not None and result.metrics.delay_mae < current_mae
    )

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "disclaimer": "SYNTHETIC data — NOT official Indian Railways operational data.",
        "test_train_numbers": baselines.get("test_train_numbers", DEFAULT_TEST_TRAINS),
        "test_rows": result.test_rows,
        "comparison": {
            "schedule_only": _baseline_entry("schedule_only"),
            "current_delay": _baseline_entry("current_delay"),
            "delay_historical_recovery": _baseline_entry("delay_historical_recovery"),
            "xgboost": xgb_entry,
        },
        "xgboost_beats_current_delay_baseline": beats_baseline,
        "analysis": _build_analysis(result, baselines, beats_baseline),
    }

    EVAL_DIR.mkdir(parents=True, exist_ok=True)
    MODEL_RESULTS_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return MODEL_RESULTS_PATH


def _build_analysis(
    result: TrainingResult,
    baselines: dict[str, Any],
    beats_baseline: bool,
) -> str:
    sched_mae = baselines.get("schedule_only", {}).get("delay_mae_minutes")
    curr_mae = baselines.get("current_delay", {}).get("delay_mae_minutes")
    xgb_mae = result.metrics.delay_mae

    lines = [
        f"XGBoost delay MAE: {xgb_mae:.4f} min (R²={result.metrics.delay_r2:.4f}).",
    ]
    if curr_mae is not None:
        delta = xgb_mae - curr_mae
        if beats_baseline:
            lines.append(
                f"XGBoost beats current-delay baseline by {abs(delta):.4f} min MAE."
            )
        else:
            lines.append(
                f"XGBoost is {delta:.4f} min MAE worse than current-delay baseline ({curr_mae:.4f}). "
                "Possible reasons: synthetic target closely tied to current_delay; "
                "additional features add noise; or model needs tuning/feature selection."
            )
    if sched_mae is not None:
        lines.append(f"Schedule-only baseline MAE: {sched_mae:.4f} min.")
    return " ".join(lines)


def run_training() -> TrainingResult:
    """Full train + evaluate + save pipeline."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    result = train_model()
    path = save_model_results(result)
    logger.info("Model saved: %s", result.model_path)
    logger.info("Metadata: %s", result.metadata_path)
    logger.info("Results: %s", path)
    logger.info(
        "Test metrics — delay MAE=%.4f RMSE=%.4f R²=%.4f",
        result.metrics.delay_mae,
        result.metrics.delay_rmse,
        result.metrics.delay_r2,
    )
    return result


def main() -> None:
    run_training()


if __name__ == "__main__":
    main()
