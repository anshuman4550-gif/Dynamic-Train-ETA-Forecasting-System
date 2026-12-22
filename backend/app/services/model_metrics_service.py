"""Load documented ML evaluation metrics from ml/evaluation artifacts."""

from __future__ import annotations

import json
from functools import lru_cache

from app.core.config import settings


@lru_cache
def get_model_metrics() -> dict:
    results_path = settings.repo_root / "ml" / "evaluation" / "model_results.json"
    metadata_path = settings.repo_root / "ml" / "models" / "xgboost_eta_v1_metadata.json"

    if not results_path.exists():
        raise FileNotFoundError(f"Evaluation results not found: {results_path}")

    results = json.loads(results_path.read_text(encoding="utf-8"))
    metadata = {}
    if metadata_path.exists():
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))

    return {
        "model_version": metadata.get("version", "xgboost_eta_v1"),
        "target_variable": metadata.get("target", "future_delay_minutes"),
        "eta_formula": metadata.get(
            "eta_formula", "remaining_scheduled_minutes + predicted_future_delay"
        ),
        "train_test_strategy": "Train-number holdout (no timestamps in dataset)",
        "test_train_numbers": results.get("test_train_numbers", []),
        "test_rows": results.get("test_rows", 0),
        "feature_count": metadata.get("feature_count"),
        "disclaimer": results.get("disclaimer", ""),
        "comparison": results.get("comparison", {}),
        "selected_model": "xgboost",
        "analysis": results.get("analysis"),
    }
