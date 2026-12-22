"""Pydantic schemas for on-demand ETA prediction."""

from pydantic import BaseModel, Field

from app.schemas.forecast import ContributingFactor, ForecastDetailResponse


class PredictionRequest(BaseModel):
    train_id: int = Field(..., description="Train number from trains.json")
    current_station: str = Field(..., min_length=2, max_length=10)
    next_station: str = Field(..., min_length=2, max_length=10)
    current_delay_minutes: float = Field(0.0, ge=0.0, le=300.0)
    current_speed_kmph: float = Field(85.0, ge=0.0, le=160.0)
    congestion_level: str = Field("Low", pattern="^(Low|Medium|High)$")
    weather_condition: str = Field(
        "Clear",
        pattern="^(Clear|Cloudy|Fog|Rain|Heavy Rain)$",
    )
    speed_restriction: int = Field(0, ge=0, le=1)
    unscheduled_stop: int = Field(0, ge=0, le=1)
    preceding_train_delay_minutes: float = Field(0.0, ge=0.0, le=120.0)


class PredictionResponse(ForecastDetailResponse):
    eta_formula: str = "remaining_scheduled_minutes + predicted_future_delay"
