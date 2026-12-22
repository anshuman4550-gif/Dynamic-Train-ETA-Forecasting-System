"""Conventional ETA baseline predictors for SIH26028."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import numpy as np
import pandas as pd


class DelayPredictor(Protocol):
    """Predict future delay in minutes."""

    name: str

    def predict_delay(self, df: pd.DataFrame) -> np.ndarray:
        ...


@dataclass(frozen=True)
class ScheduleOnlyBaseline:
    """Baseline 1: assume train recovers to schedule — zero future delay."""

    name: str = "schedule_only"

    def predict_delay(self, df: pd.DataFrame) -> np.ndarray:
        return np.zeros(len(df), dtype=float)


@dataclass(frozen=True)
class CurrentDelayBaseline:
    """Baseline 2: current delay fully propagates to next station."""

    name: str = "current_delay"

    def predict_delay(self, df: pd.DataFrame) -> np.ndarray:
        return df["current_delay_minutes"].to_numpy(dtype=float)


@dataclass
class HistoricalRecoveryBaseline:
    """
    Baseline 3: blend current delay with historical section delay.

    predicted_future_delay = alpha * current_delay + (1 - alpha) * historical_section_delay

    Alpha is fit on the training split only (data-driven, not hand-tuned).
    """

    name: str = "delay_historical_recovery"
    alpha: float = 0.5

    def predict_delay(self, df: pd.DataFrame) -> np.ndarray:
        current = df["current_delay_minutes"].to_numpy(dtype=float)
        historical = df["historical_section_delay_minutes"].to_numpy(dtype=float)
        return self.alpha * current + (1.0 - self.alpha) * historical


def predict_eta_minutes_from_now(
    df: pd.DataFrame,
    predicted_future_delay: np.ndarray,
) -> np.ndarray:
    """
    Convert predicted future delay to ETA minutes from now.

    ETA = remaining scheduled journey time + predicted future delay
    """
    remaining = df["remaining_scheduled_minutes"].to_numpy(dtype=float)
    return remaining + predicted_future_delay


def fit_recovery_alpha(
    train_df: pd.DataFrame,
    target_col: str = "future_delay_minutes",
    n_grid: int = 101,
) -> float:
    """
    Select blend weight alpha on training data by minimizing delay MAE.

    Uses only features available at prediction time (current + historical section delay).
    """
    current = train_df["current_delay_minutes"].to_numpy(dtype=float)
    historical = train_df["historical_section_delay_minutes"].to_numpy(dtype=float)
    actual = train_df[target_col].to_numpy(dtype=float)

    best_alpha = 0.5
    best_mae = float("inf")

    for alpha in np.linspace(0.0, 1.0, n_grid):
        predicted = alpha * current + (1.0 - alpha) * historical
        mae = float(np.mean(np.abs(predicted - actual)))
        if mae < best_mae:
            best_mae = mae
            best_alpha = float(alpha)

    return best_alpha


def get_all_baselines(train_df: pd.DataFrame) -> list[DelayPredictor]:
    """Return configured baseline predictors with alpha fit on training data."""
    alpha = fit_recovery_alpha(train_df)
    return [
        ScheduleOnlyBaseline(),
        CurrentDelayBaseline(),
        HistoricalRecoveryBaseline(alpha=alpha),
    ]
