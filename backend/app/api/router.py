"""API v1 router aggregation."""

from fastapi import APIRouter

from app.api.routes import predict, realtime, trains

api_router = APIRouter()
api_router.include_router(trains.router)
api_router.include_router(predict.router)
api_router.include_router(realtime.router)
