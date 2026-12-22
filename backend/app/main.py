"""SIH26028 Dynamic Train ETA — FastAPI application."""

from __future__ import annotations

import asyncio
import logging
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import settings
from app.core.logging_config import setup_logging
from app.db.session import check_database_connection
from app.ml.predictor import get_eta_engine, is_model_loaded
from app.schemas.common import HealthResponse

logger = logging.getLogger(__name__)

# Repo root on sys.path for ml/simulator imports
if str(settings.repo_root) not in sys.path:
    sys.path.insert(0, str(settings.repo_root))


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    from app.services.fleet_init import initialize_fleet_states

    initialize_fleet_states(force=True)
    try:
        await asyncio.to_thread(get_eta_engine)
        logger.info("ML model preloaded at startup")
    except Exception as exc:
        logger.warning("ML model not loaded at startup: %s", exc)
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Dynamic ETA forecasting API for SIH26028. "
        "**Uses SYNTHETIC prototype data** — not an official Indian Railways live feed."
    ),
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.api_v1_prefix)


@app.get("/health", response_model=HealthResponse, tags=["health"])
def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        app_version=settings.app_version,
        model_loaded=is_model_loaded(),
        database_connected=check_database_connection(),
    )


@app.get("/", tags=["health"])
def root() -> dict:
    return {
        "service": settings.app_name,
        "docs": "/docs",
        "health": "/health",
        "api_v1": settings.api_v1_prefix,
        "disclaimer": "SYNTHETIC prototype — NOT official Indian Railways operational data",
    }
