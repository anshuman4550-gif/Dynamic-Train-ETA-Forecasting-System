"""Train REST API routes."""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from app.schemas.forecast import ForecastDetailResponse, ForecastResponse
from app.schemas.risk import RiskAssessment
from app.schemas.train import TrainDetail, TrainListResponse, TrainSummary
from app.services.forecast_service import get_forecast_with_factors
from app.services.metadata_service import TrainNotFoundError, get_train_detail, list_trains
from app.services.risk_service import get_risk_assessment

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/trains", tags=["trains"])


@router.get("", response_model=TrainListResponse, summary="List all trains")
def get_trains() -> TrainListResponse:
    try:
        trains = [TrainSummary(**t) for t in list_trains()]
        return TrainListResponse(trains=trains, count=len(trains))
    except FileNotFoundError:
        logger.exception("Train metadata files unavailable")
        raise HTTPException(
            status_code=503,
            detail="Train metadata service is temporarily unavailable",
        ) from None


@router.get("/{train_id}", response_model=TrainDetail, summary="Get train details and route")
def get_train(train_id: int) -> TrainDetail:
    try:
        detail = get_train_detail(train_id)
        return TrainDetail(**detail)
    except TrainNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get(
    "/{train_id}/forecast",
    response_model=ForecastDetailResponse,
    summary="Get dynamic ETA forecast for a train",
)
def get_train_forecast(train_id: int) -> ForecastDetailResponse:
    try:
        forecast = get_forecast_with_factors(train_id)
        return ForecastDetailResponse(**forecast)
    except TrainNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except RuntimeError as exc:
        logger.error("Forecast failed for train %s: %s", train_id, exc)
        raise HTTPException(status_code=503, detail=f"ML engine unavailable: {exc}") from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get(
    "/{train_id}/risk",
    response_model=RiskAssessment,
    summary="Get delay and congestion risk assessment",
)
def get_train_risk(train_id: int) -> RiskAssessment:
    try:
        risk = get_risk_assessment(train_id)
        return RiskAssessment(**risk)
    except TrainNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=f"ML engine unavailable: {exc}") from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
