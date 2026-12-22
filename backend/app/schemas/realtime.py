"""Pydantic schemas for WebSocket realtime API."""

from typing import Any, Literal

from pydantic import BaseModel, Field


class RealtimeStateUpdate(BaseModel):
    """Simulated or client-provided train state update."""

    train_id: int
    current_station: str
    next_station: str
    current_delay_minutes: float = 0.0
    current_speed_kmph: float = 85.0
    distance_to_next_station_km: float | None = Field(default=None, gt=0)
    historical_section_delay_minutes: float = 3.0
    station_dwell_minutes: float = 4.0
    congestion_level: str = "Low"
    weather_condition: str = "Clear"
    speed_restriction: int = Field(0, ge=0, le=1)
    unscheduled_stop: int = Field(0, ge=0, le=1)
    preceding_train_delay_minutes: float = 0.0
    remaining_scheduled_minutes: float | None = Field(default=None, gt=0)
    latitude: float | None = None
    longitude: float | None = None
    event_type: str | None = None
    timestamp: str | None = None


class RealtimeClientMessage(BaseModel):
    action: Literal[
        "subscribe",
        "subscribe_fleet",
        "state_update",
        "start_simulation",
        "start_demo_scenario",
        "stop_simulation",
    ]
    train_id: int | None = None
    state: RealtimeStateUpdate | None = None
    update_interval_seconds: float | None = None


class RealtimeConnectionMessage(BaseModel):
    type: Literal["connection"] = "connection"
    status: Literal["connected"] = "connected"
    message: str = "WebSocket connected"


class EtaUpdateMessage(BaseModel):
    type: Literal["eta_update"] = "eta_update"
    timestamp: str
    train_id: int
    current_station: str
    next_station: str
    latitude: float | None = None
    longitude: float | None = None
    current_delay_minutes: float
    predicted_delay_minutes: float
    predicted_eta_minutes_from_now: float
    predicted_eta_clock: str | None = None
    delay_trend: str
    model_version: str
    congestion_level: str
    weather_condition: str
    event_type: str | None = None
    risk_level: str
    upcoming_stations: list[dict[str, Any]] = Field(default_factory=list)
    state: dict[str, Any]
    forecast: dict[str, Any]
    data_source: str = "SIMULATED realtime — not official Indian Railways live feed"


class RealtimeErrorMessage(BaseModel):
    type: Literal["error"] = "error"
    message: str
