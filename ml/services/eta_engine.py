"""
Dynamic ETA prediction engine.

Accepts current train state, applies optional simulated operational events,
runs XGBoost inference, and returns updated ETA forecasts.
"""

from __future__ import annotations

import json
import logging
from copy import deepcopy
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any

import joblib
import numpy as np

from ml.services.feature_builder import TrainState, build_inference_features, validate_train_state
from ml.training.train_xgboost import METADATA_PATH, MODEL_PATH, MODEL_VERSION

logger = logging.getLogger(__name__)

TREND_THRESHOLD_MINUTES = 0.5


class OperationalEvent(str, Enum):
    """Simulated operational events that modify train state before re-prediction."""

    NORMAL_OPERATION = "NORMAL_OPERATION"
    CONGESTION = "CONGESTION"
    SPEED_RESTRICTION = "SPEED_RESTRICTION"
    UNSCHEDULED_STOP = "UNSCHEDULED_STOP"
    WEATHER_CHANGE = "WEATHER_CHANGE"
    CONGESTION_CLEARED = "CONGESTION_CLEARED"


@dataclass
class EventApplication:
    """Record of a simulated event applied to state."""

    event: OperationalEvent
    source: str = "simulated"
    changes: dict[str, Any] = field(default_factory=dict)


@dataclass
class ForecastResult:
    """ETA forecast for one prediction call."""

    train_id: int
    current_station: str
    next_station: str
    predicted_eta_minutes_from_now: float
    predicted_delay_minutes: float
    delay_trend: str
    model_version: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "train_id": self.train_id,
            "current_station": self.current_station,
            "next_station": self.next_station,
            "predicted_eta_minutes_from_now": round(self.predicted_eta_minutes_from_now, 2),
            "predicted_delay_minutes": round(self.predicted_delay_minutes, 2),
            "delay_trend": self.delay_trend,
            "model_version": self.model_version,
        }


class DynamicEtaEngine:
    """
    Reusable dynamic ETA engine.

    Maintains the last forecast per train_id to compute delay_trend on updates.
    """

    def __init__(
        self,
        model_path: Path | None = None,
        metadata_path: Path | None = None,
    ) -> None:
        path = model_path or MODEL_PATH
        if not path.exists():
            raise FileNotFoundError(f"Model not found: {path}. Run training first.")

        bundle = joblib.load(path)
        self._model = bundle["model"]
        self._feature_columns: list[str] = bundle["feature_columns"]

        meta_path = metadata_path or METADATA_PATH
        if meta_path.exists():
            self._metadata = json.loads(meta_path.read_text(encoding="utf-8"))
            self._model_version = self._metadata.get("model_version", MODEL_VERSION)
        else:
            self._metadata = {}
            self._model_version = MODEL_VERSION

        self._last_forecast: dict[int, ForecastResult] = {}

    @property
    def model_version(self) -> str:
        return self._model_version

    def apply_event(
        self,
        state: TrainState,
        event: OperationalEvent,
        payload: dict[str, Any] | None = None,
    ) -> tuple[TrainState, EventApplication]:
        """
        Apply a simulated operational event to train state.

        Returns new state and an audit record. Does not mutate input state.
        """
        new_state = deepcopy(state)
        changes: dict[str, Any] = {}
        payload = payload or {}

        if event == OperationalEvent.NORMAL_OPERATION:
            changes["note"] = "No state mutation — baseline operational snapshot"

        elif event == OperationalEvent.CONGESTION:
            new_state.congestion_level = "High"
            changes["congestion_level"] = "High"

        elif event == OperationalEvent.CONGESTION_CLEARED:
            new_state.congestion_level = "Low"
            changes["congestion_level"] = "Low"

        elif event == OperationalEvent.SPEED_RESTRICTION:
            new_state.speed_restriction = 1
            if "current_speed_kmph" in payload:
                new_state.current_speed_kmph = float(payload["current_speed_kmph"])
            else:
                new_state.current_speed_kmph = max(30.0, new_state.current_speed_kmph * 0.7)
            changes["speed_restriction"] = 1
            changes["current_speed_kmph"] = new_state.current_speed_kmph

        elif event == OperationalEvent.UNSCHEDULED_STOP:
            new_state.unscheduled_stop = 1
            new_state.current_speed_kmph = 0.0
            new_state.current_delay_minutes += float(payload.get("extra_delay_minutes", 5.0))
            changes["unscheduled_stop"] = 1
            changes["current_speed_kmph"] = 0.0
            if "extra_delay_minutes" in payload:
                changes["extra_delay_minutes"] = payload["extra_delay_minutes"]

        elif event == OperationalEvent.WEATHER_CHANGE:
            if "weather_condition" not in payload:
                raise ValueError("WEATHER_CHANGE requires payload['weather_condition']")
            new_state.weather_condition = str(payload["weather_condition"])
            changes["weather_condition"] = new_state.weather_condition

        else:
            raise ValueError(f"Unsupported event: {event}")

        application = EventApplication(event=event, source="simulated", changes=changes)
        return new_state, application

    def _compute_delay_trend(
        self,
        train_id: int,
        predicted_delay: float,
    ) -> str:
        previous = self._last_forecast.get(train_id)
        if previous is None:
            return "initial"

        delta = predicted_delay - previous.predicted_delay_minutes
        if delta > TREND_THRESHOLD_MINUTES:
            return "increasing"
        if delta < -TREND_THRESHOLD_MINUTES:
            return "decreasing"
        return "stable"

    def predict(self, state: TrainState, *, update_history: bool = True) -> ForecastResult:
        """
        Predict ETA from current train state using XGBoost.

        Recalculates from the provided state — no hardcoded outcomes.
        Set update_history=False for auxiliary segment forecasts so trend state
        is not overwritten (e.g. multi-station route forecasts).
        """
        validate_train_state(state)

        features = build_inference_features(state, self._feature_columns)
        predicted_delay = float(self._model.predict(features)[0])
        predicted_delay = max(0.0, predicted_delay)

        predicted_eta = state.remaining_scheduled_minutes + predicted_delay
        trend = self._compute_delay_trend(state.train_id, predicted_delay)

        result = ForecastResult(
            train_id=state.train_id,
            current_station=state.current_station,
            next_station=state.next_station,
            predicted_eta_minutes_from_now=predicted_eta,
            predicted_delay_minutes=predicted_delay,
            delay_trend=trend,
            model_version=self._model_version,
        )
        if update_history:
            self._last_forecast[state.train_id] = result
        return result

    def predict_with_event(
        self,
        state: TrainState,
        event: OperationalEvent,
        payload: dict[str, Any] | None = None,
    ) -> tuple[ForecastResult, EventApplication]:
        """Apply simulated event then predict from updated state."""
        updated_state, application = self.apply_event(state, event, payload)
        forecast = self.predict(updated_state)
        return forecast, application

    def get_last_forecast(self, train_id: int) -> ForecastResult | None:
        return self._last_forecast.get(train_id)

    def clear_history(self, train_id: int | None = None) -> None:
        if train_id is None:
            self._last_forecast.clear()
        else:
            self._last_forecast.pop(train_id, None)
