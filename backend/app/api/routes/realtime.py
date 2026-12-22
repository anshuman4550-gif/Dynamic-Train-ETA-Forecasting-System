"""WebSocket realtime ETA updates."""

from __future__ import annotations

import asyncio
import json
import logging
import sys
from datetime import datetime, timezone

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.config import settings
from app.ml.predictor import get_eta_engine
from app.schemas.realtime import (
    EtaUpdateMessage,
    RealtimeClientMessage,
    RealtimeConnectionMessage,
    RealtimeErrorMessage,
)
from app.services.fleet_init import initialize_fleet_states
from app.services.forecast_service import simulator_update_to_state
from app.services.metadata_service import TrainNotFoundError, get_route_segment_for_pair
from app.services.risk_service import compute_risk_from_state
from app.services.route_forecast_service import get_upcoming_station_forecasts

logger = logging.getLogger(__name__)

_WS_ETA_ERROR = "Unable to compute ETA update. Please try again."
_WS_SIM_ERROR = "Simulation error. Please try again."
_WS_TRAIN_NOT_FOUND = "Train not found."
_WS_INVALID_MESSAGE = "Invalid message."

router = APIRouter(tags=["realtime"])

if str(str(settings.repo_root)) not in sys.path:
    sys.path.insert(0, str(settings.repo_root))

from simulator import SimulatorConfig, TrainSimulator


def _clock_eta(minutes_from_now: float) -> str:
    now = datetime.now(timezone.utc)
    total = int(now.hour) * 60 + int(now.minute) + int(round(minutes_from_now))
    total %= 24 * 60
    return f"{total // 60:02d}:{total % 60:02d}"


def _normalize_state_dict(raw: dict) -> dict:
    train_id = int(raw["train_id"])
    current = str(raw["current_station"])
    nxt = str(raw["next_station"])
    segment = get_route_segment_for_pair(train_id, current, nxt)
    dist = raw.get("distance_to_next_station_km")
    remaining = raw.get("remaining_scheduled_minutes")
    merged = {
        **raw,
        "train_id": train_id,
        "current_station": current,
        "next_station": nxt,
        "distance_to_next_station_km": float(
            dist if dist is not None else segment["distance_to_next_station_km"]
        ),
        "remaining_scheduled_minutes": float(
            remaining if remaining is not None else segment["remaining_scheduled_minutes"]
        ),
        "timestamp": raw.get("timestamp") or datetime.now(timezone.utc).isoformat(),
    }
    if "speed" in merged and "current_speed_kmph" not in merged:
        merged["current_speed_kmph"] = merged["speed"]
    return merged


def _build_eta_update_payload(state_dict: dict) -> dict:
    """Run ML inference and build ETA update payload (blocking — use via asyncio.to_thread)."""
    normalized = _normalize_state_dict(state_dict)
    train_state = simulator_update_to_state(normalized)
    engine = get_eta_engine()
    forecast = engine.predict(train_state)
    forecast_dict = forecast.to_dict()
    risk = compute_risk_from_state(forecast_dict, normalized)
    upcoming = get_upcoming_station_forecasts(train_state)

    msg = EtaUpdateMessage(
        timestamp=normalized["timestamp"],
        train_id=forecast.train_id,
        current_station=forecast.current_station,
        next_station=forecast.next_station,
        latitude=normalized.get("latitude"),
        longitude=normalized.get("longitude"),
        current_delay_minutes=float(normalized.get("current_delay_minutes", 0)),
        predicted_delay_minutes=forecast.predicted_delay_minutes,
        predicted_eta_minutes_from_now=forecast.predicted_eta_minutes_from_now,
        predicted_eta_clock=_clock_eta(forecast.predicted_eta_minutes_from_now),
        delay_trend=forecast.delay_trend,
        model_version=forecast.model_version,
        congestion_level=str(normalized.get("congestion_level", "Low")),
        weather_condition=str(normalized.get("weather_condition", "Clear")),
        event_type=normalized.get("event_type"),
        risk_level=risk["risk_level"],
        upcoming_stations=upcoming,
        state=normalized,
        forecast=forecast_dict,
    )
    return msg.model_dump()


async def _send_eta_update(websocket: WebSocket, state_dict: dict) -> None:
    try:
        payload = await asyncio.to_thread(_build_eta_update_payload, state_dict)
        await websocket.send_json(payload)
    except TrainNotFoundError as exc:
        logger.warning("ETA update train not found: %s", exc)
        await websocket.send_json(RealtimeErrorMessage(message=_WS_TRAIN_NOT_FOUND).model_dump())
    except ValueError as exc:
        logger.warning("ETA update validation failed: %s", exc)
        await websocket.send_json(
            RealtimeErrorMessage(message="Invalid train state for ETA update.").model_dump()
        )
    except Exception:
        logger.exception("ETA update failed")
        await websocket.send_json(RealtimeErrorMessage(message=_WS_ETA_ERROR).model_dump())


@router.websocket("/realtime")
async def realtime_eta_websocket(websocket: WebSocket) -> None:
    await websocket.accept()
    initialize_fleet_states()
    await websocket.send_json(
        RealtimeConnectionMessage(message="WebSocket connected — send subscribe to receive ETA updates").model_dump()
    )
    logger.info("WebSocket client connected")

    simulation_task: asyncio.Task | None = None
    demo_task: asyncio.Task | None = None
    stop_event = asyncio.Event()

    async def run_simulation(train_id: int, interval: float) -> None:
        config = SimulatorConfig(
            train_id=train_id,
            update_interval_seconds=interval,
            event_probability=settings.simulator_event_probability,
            max_updates=None,
        )
        sim = TrainSimulator(config)
        try:
            for update in sim.run():
                if stop_event.is_set():
                    break
                await _send_eta_update(websocket, update.to_dict())
                await asyncio.sleep(interval)
        except asyncio.CancelledError:
            pass
        except Exception:
            logger.exception("Simulation error")
            await websocket.send_json(
                RealtimeErrorMessage(message=_WS_SIM_ERROR).model_dump()
            )

    async def run_demo_scenario(train_id: int) -> None:
        """Scripted SIH demo: Normal → Congestion → Speed Restriction → Stop → Clear."""
        from app.services.forecast_service import build_train_state

        steps = [
            (0, "normal", "DEMO: Normal operation"),
            (8, "congestion", "DEMO: Congestion detected"),
            (16, "speed_restriction", "DEMO: Speed restriction"),
            (24, "unscheduled_stop", "DEMO: Unscheduled stop"),
            (32, "clear_congestion", "DEMO: Congestion cleared"),
        ]
        base_state = build_train_state(train_id).__dict__

        prev = 0
        for delay_sec, event, _label in steps:
            if stop_event.is_set():
                break
            await asyncio.sleep(max(0.1, delay_sec - prev))
            prev = delay_sec
            if stop_event.is_set():
                break

            state = dict(base_state)
            state["event_type"] = event
            delay = float(state.get("current_delay_minutes", 0))
            speed = float(state.get("current_speed_kmph", 85))

            if event == "congestion":
                state.update(
                    {
                        "congestion_level": "High",
                        "current_delay_minutes": delay + 8,
                        "current_speed_kmph": max(40, speed * 0.7),
                    }
                )
            elif event == "speed_restriction":
                state.update(
                    {
                        "speed_restriction": 1,
                        "current_delay_minutes": delay + 5,
                        "current_speed_kmph": max(35, speed * 0.55),
                    }
                )
            elif event == "unscheduled_stop":
                state.update(
                    {
                        "unscheduled_stop": 1,
                        "current_delay_minutes": delay + 12,
                        "current_speed_kmph": 0,
                    }
                )
            elif event == "clear_congestion":
                state.update(
                    {
                        "congestion_level": "Low",
                        "speed_restriction": 0,
                        "unscheduled_stop": 0,
                        "current_speed_kmph": min(95, speed * 1.1 or 85),
                    }
                )
            else:
                state.update(
                    {
                        "congestion_level": "Low",
                        "speed_restriction": 0,
                        "unscheduled_stop": 0,
                    }
                )

            base_state = state
            await _send_eta_update(websocket, state)

    try:
        while True:
            raw = await websocket.receive_text()
            try:
                payload = json.loads(raw)
                message = RealtimeClientMessage.model_validate(payload)
            except (json.JSONDecodeError, ValueError):
                await websocket.send_json(
                    RealtimeErrorMessage(message=_WS_INVALID_MESSAGE).model_dump()
                )
                continue

            if message.action == "stop_simulation":
                stop_event.set()
                for task in (simulation_task, demo_task):
                    if task and not task.done():
                        task.cancel()
                stop_event = asyncio.Event()
                continue

            if message.action == "subscribe":
                if message.train_id is None:
                    await websocket.send_json(
                        RealtimeErrorMessage(message="train_id required").model_dump()
                    )
                    continue
                from app.services.forecast_service import build_train_state

                try:
                    state = build_train_state(message.train_id)
                except TrainNotFoundError:
                    await websocket.send_json(
                        RealtimeErrorMessage(message=_WS_TRAIN_NOT_FOUND).model_dump()
                    )
                    continue
                await _send_eta_update(websocket, state.__dict__)
                continue

            if message.action == "subscribe_fleet":
                from app.services.forecast_service import build_train_state
                from app.services.metadata_service import list_trains

                for train in list_trains():
                    if stop_event.is_set():
                        break
                    tid = train["train_id"]
                    try:
                        state = build_train_state(tid)
                    except TrainNotFoundError:
                        logger.warning("Skipping missing train %s in fleet subscribe", tid)
                        continue
                    await _send_eta_update(websocket, state.__dict__)
                continue

            if message.action == "start_simulation":
                if message.train_id is None:
                    await websocket.send_json(
                        RealtimeErrorMessage(message="train_id required").model_dump()
                    )
                    continue
                stop_event.set()
                for task in (simulation_task, demo_task):
                    if task and not task.done():
                        task.cancel()
                stop_event = asyncio.Event()
                interval = message.update_interval_seconds or settings.simulator_update_interval
                simulation_task = asyncio.create_task(run_simulation(message.train_id, interval))
                continue

            if message.action == "start_demo_scenario":
                if message.train_id is None:
                    await websocket.send_json(
                        RealtimeErrorMessage(message="train_id required").model_dump()
                    )
                    continue
                from app.services.forecast_service import build_train_state

                try:
                    build_train_state(message.train_id)
                except TrainNotFoundError:
                    await websocket.send_json(
                        RealtimeErrorMessage(message=_WS_TRAIN_NOT_FOUND).model_dump()
                    )
                    continue
                stop_event.set()
                for task in (simulation_task, demo_task):
                    if task and not task.done():
                        task.cancel()
                stop_event = asyncio.Event()
                demo_task = asyncio.create_task(run_demo_scenario(message.train_id))
                continue

            if message.action == "state_update":
                if message.state is None:
                    await websocket.send_json(
                        RealtimeErrorMessage(message="state required").model_dump()
                    )
                    continue
                await _send_eta_update(websocket, message.state.model_dump())
                continue

    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected")
    finally:
        stop_event.set()
        for task in (simulation_task, demo_task):
            if task and not task.done():
                task.cancel()
