"""Pydantic schemas for train API."""

from pydantic import BaseModel, Field


class TrainSummary(BaseModel):
    train_id: int = Field(..., description="Train number")
    train_name: str
    train_type: str
    source: str
    destination: str
    station_count: int


class RouteStop(BaseModel):
    station_code: str
    station_name: str
    station_sequence: int
    arrival: str
    departure: str
    distance_from_source_km: float


class TrainDetail(TrainSummary):
    route: list[RouteStop]
    data_source: str = Field(
        default="SYNTHETIC metadata from trains.json / schedules.json",
        description="Not official Indian Railways live data",
    )


class TrainListResponse(BaseModel):
    trains: list[TrainSummary]
    count: int
    data_source: str = "SYNTHETIC metadata — not official Indian Railways live feed"
