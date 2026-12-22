"""Pydantic schemas for documented ML evaluation metrics."""

from pydantic import BaseModel, Field


class ModelMetricsEntry(BaseModel):
    delay_mae_minutes: float | None = None
    delay_rmse_minutes: float | None = None
    delay_r2: float | None = None
    eta_mae_minutes: float | None = None
    eta_rmse_minutes: float | None = None


class ModelMetricsResponse(BaseModel):
    model_version: str
    target_variable: str = "future_delay_minutes"
    eta_formula: str = "remaining_scheduled_minutes + predicted_future_delay"
    train_test_strategy: str
    test_train_numbers: list[int]
    test_rows: int
    feature_count: int | None = None
    disclaimer: str
    comparison: dict[str, ModelMetricsEntry]
    selected_model: str = "xgboost"
    analysis: str | None = None
    data_source: str = Field(
        default="Metrics from held-out test evaluation on SYNTHETIC training data"
    )
