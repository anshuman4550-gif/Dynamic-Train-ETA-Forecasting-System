"""Pydantic schemas for delay risk API."""

from pydantic import BaseModel, Field


class RiskAssessment(BaseModel):
    train_id: int
    risk_level: str = Field(..., description="LOW | MEDIUM | HIGH")
    delay_trend: str
    summary: str
    congestion_level: str
    predicted_delay_minutes: float
    current_delay_minutes: float
    data_source: str = "Risk assessment on SYNTHETIC/operational state"
