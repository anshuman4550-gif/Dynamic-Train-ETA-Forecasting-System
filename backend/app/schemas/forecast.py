"""Pydantic schemas for ETA forecast API."""

from pydantic import BaseModel, Field


class ForecastResponse(BaseModel):
    train_id: int
    current_station: str
    next_station: str
    predicted_eta_minutes_from_now: float
    predicted_delay_minutes: float
    delay_trend: str
    model_version: str
    data_source: str = Field(
        default="ML prediction on SYNTHETIC/operational state — not official IR live feed"
    )


class ContributingFactor(BaseModel):
    factor: str
    value: str
    impact: str


class ForecastDetailResponse(ForecastResponse):
    contributing_factors: list[ContributingFactor] = Field(default_factory=list)
    current_delay_minutes: float | None = None
    congestion_level: str | None = None
    weather_condition: str | None = None
