"""Multi-station route ETA forecasts using the ML engine per segment."""

from __future__ import annotations

from app.ml.predictor import get_eta_engine
from app.services.metadata_service import get_route_segment_for_pair, get_train_detail
from ml.services.feature_builder import TrainState


def _parse_hhmm(value: str) -> int:
    parts = value.split(":")
    return int(parts[0]) * 60 + int(parts[1])


def _format_hhmm(total_minutes: int) -> str:
    total_minutes = total_minutes % (24 * 60)
    return f"{total_minutes // 60:02d}:{total_minutes % 60:02d}"


def _add_minutes_to_hhmm(hhmm: str, minutes: float) -> str:
    return _format_hhmm(_parse_hhmm(hhmm) + int(round(minutes)))


def get_upcoming_station_forecasts(state: TrainState) -> list[dict]:
    """
    Predict delay/ETA for each upcoming stop by running the ML model at each route segment.

    Propagates predicted delay forward: the delay predicted at each stop becomes the
    current_delay_minutes input for the next segment forecast.
    """
    detail = get_train_detail(state.train_id)
    route = detail["route"]
    engine = get_eta_engine()

    station_indexes = [
        i for i, stop in enumerate(route) if stop["station_code"] == state.current_station
    ]
    if not station_indexes:
        raise ValueError(
            f"Station {state.current_station!r} not found on route for train {state.train_id}"
        )
    start_idx = station_indexes[0]

    forecasts: list[dict] = []
    accumulated_delay = state.current_delay_minutes

    for i in range(start_idx, len(route)):
        stop = route[i]
        if i < len(route) - 1:
            nxt = route[i + 1]
            segment = get_route_segment_for_pair(
                state.train_id, stop["station_code"], nxt["station_code"]
            )
        else:
            nxt = stop
            segment = {"distance_to_next_station_km": 1.0, "remaining_scheduled_minutes": 10.0}

        segment_state = TrainState(
            train_id=state.train_id,
            current_station=stop["station_code"],
            next_station=nxt["station_code"] if i < len(route) - 1 else stop["station_code"],
            current_delay_minutes=accumulated_delay,
            current_speed_kmph=state.current_speed_kmph,
            distance_to_next_station_km=float(segment["distance_to_next_station_km"]),
            historical_section_delay_minutes=state.historical_section_delay_minutes,
            station_dwell_minutes=state.station_dwell_minutes,
            congestion_level=state.congestion_level,
            weather_condition=state.weather_condition,
            speed_restriction=state.speed_restriction,
            unscheduled_stop=state.unscheduled_stop,
            preceding_train_delay_minutes=state.preceding_train_delay_minutes,
            remaining_scheduled_minutes=float(segment["remaining_scheduled_minutes"]),
        )

        result = engine.predict(segment_state, update_history=False)
        delay_at_station = result.predicted_delay_minutes
        scheduled = stop["arrival"]
        predicted_arrival = _add_minutes_to_hhmm(scheduled, delay_at_station)

        forecasts.append(
            {
                "station_code": stop["station_code"],
                "station_name": stop["station_name"],
                "station_sequence": stop["station_sequence"],
                "scheduled_arrival": scheduled,
                "predicted_arrival": predicted_arrival,
                "predicted_delay_minutes": round(delay_at_station, 1),
                "status": "current" if i == start_idx else "upcoming",
            }
        )

        accumulated_delay = delay_at_station

    return forecasts
