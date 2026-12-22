"""On-demand ETA prediction and model metrics routes."""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from app.schemas.model_metrics import ModelMetricsResponse
from app.schemas.prediction import PredictionRequest, PredictionResponse
from app.services.forecast_service import predict_from_state_dict
from app.services.metadata_service import TrainNotFoundError
from app.services.model_metrics_service import get_model_metrics

logger = logging.getLogger(__name__)

router = APIRouter(tags=["prediction"])


@router.post(
    "/predict",
    response_model=PredictionResponse,
    summary="Predict ETA from operational inputs",
)
def predict_eta(request: PredictionRequest) -> PredictionResponse:
    try:
        result = predict_from_state_dict(request.model_dump())
        return PredictionResponse(**result)
    except TrainNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except RuntimeError as exc:
        logger.error("Prediction failed: %s", exc)
        raise HTTPException(status_code=503, detail=f"ML engine unavailable: {exc}") from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get(
    "/model/metrics",
    response_model=ModelMetricsResponse,
    summary="Documented ML evaluation metrics (held-out test set)",
)
def model_metrics() -> ModelMetricsResponse:
    try:
        metrics = get_model_metrics()
        return ModelMetricsResponse(**metrics)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
