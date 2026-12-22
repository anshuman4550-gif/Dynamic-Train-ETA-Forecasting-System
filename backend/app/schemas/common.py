"""Common API schemas."""

from pydantic import BaseModel


class ErrorResponse(BaseModel):
    detail: str


class HealthResponse(BaseModel):
    status: str
    app_version: str
    model_loaded: bool
    database_connected: bool
    data_source_disclaimer: str = (
        "SYNTHETIC prototype data — NOT official Indian Railways operational feed"
    )
