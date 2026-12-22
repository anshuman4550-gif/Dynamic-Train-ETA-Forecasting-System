"""Load train and schedule metadata from data/raw JSON files."""

from __future__ import annotations

import json
import logging
from functools import lru_cache
from pathlib import Path

import pandas as pd

from app.core.config import settings

logger = logging.getLogger(__name__)


class TrainNotFoundError(Exception):
    pass


@lru_cache
def _load_trains_df() -> pd.DataFrame:
    path = settings.data_raw_path / "trains.json"
    if not path.exists():
        raise FileNotFoundError(f"trains.json not found at {path}")
    return pd.DataFrame(json.loads(path.read_text(encoding="utf-8")))


@lru_cache
def _load_schedules_df() -> pd.DataFrame:
    path = settings.data_raw_path / "schedules.json"
    if not path.exists():
        raise FileNotFoundError(f"schedules.json not found at {path}")
    return pd.DataFrame(json.loads(path.read_text(encoding="utf-8")))


def list_trains() -> list[dict]:
    trains = _load_trains_df()
    schedules = _load_schedules_df()
    counts = schedules.groupby("train_number").size().to_dict()

    result = []
    for _, row in trains.iterrows():
        tid = int(row["train_number"])
        result.append(
            {
                "train_id": tid,
                "train_name": row["train_name"],
                "train_type": row["train_type"],
                "source": row["source"],
                "destination": row["destination"],
                "station_count": int(counts.get(tid, 0)),
            }
        )
    return result


def get_train_detail(train_id: int) -> dict:
    trains = _load_trains_df()
    schedules = _load_schedules_df()

    train_row = trains[trains["train_number"] == train_id]
    if train_row.empty:
        raise TrainNotFoundError(f"Train {train_id} not found")

    route_df = schedules[schedules["train_number"] == train_id].sort_values(
        "station_sequence"
    )
    if route_df.empty:
        raise TrainNotFoundError(f"No schedule route for train {train_id}")

    row = train_row.iloc[0]
    route = [
        {
            "station_code": r["station_code"],
            "station_name": r["station_name"],
            "station_sequence": int(r["station_sequence"]),
            "arrival": r["arrival"],
            "departure": r["departure"],
            "distance_from_source_km": float(r["distance_from_source_km"]),
        }
        for _, r in route_df.iterrows()
    ]

    return {
        "train_id": train_id,
        "train_name": row["train_name"],
        "train_type": row["train_type"],
        "source": row["source"],
        "destination": row["destination"],
        "station_count": len(route),
        "route": route,
    }


def get_route_segment(train_id: int, segment_index: int = 0) -> dict:
    """Return current/next station pair and segment distance for initial state."""
    detail = get_train_detail(train_id)
    route = detail["route"]
    if segment_index >= len(route) - 1:
        segment_index = max(0, len(route) - 2)

    current = route[segment_index]
    nxt = route[segment_index + 1]
    return _segment_from_stops(current, nxt, route, segment_index)


def get_route_segment_for_pair(
    train_id: int, current_station: str, next_station: str
) -> dict:
    """Return timetable segment metrics for a current→next station pair on the route."""
    detail = get_train_detail(train_id)
    route = detail["route"]

    for i, stop in enumerate(route):
        if stop["station_code"] != current_station:
            continue
        if i + 1 < len(route) and route[i + 1]["station_code"] == next_station:
            return _segment_from_stops(stop, route[i + 1], route, i)

    raise ValueError(
        f"Segment {current_station}→{next_station} is not a consecutive stop pair on train {train_id}"
    )


def _segment_from_stops(
    current: dict, nxt: dict, route: list[dict], segment_index: int
) -> dict:
    distance = nxt["distance_from_source_km"] - current["distance_from_source_km"]
    remaining = sum(
        _parse_schedule_minutes(route[i], route[i + 1])
        for i in range(segment_index, len(route) - 1)
    )
    return {
        "current_station": current["station_code"],
        "next_station": nxt["station_code"],
        "station_sequence": current["station_sequence"],
        "distance_to_next_station_km": max(distance, 1.0),
        "remaining_scheduled_minutes": max(remaining, 10.0),
    }


def _parse_schedule_minutes(from_stop: dict, to_stop: dict) -> float:
    """Rough inter-station scheduled minutes from HH:MM strings."""
    dep = from_stop["departure"].split(":")
    arr = to_stop["arrival"].split(":")
    dep_m = int(dep[0]) * 60 + int(dep[1])
    arr_m = int(arr[0]) * 60 + int(arr[1])
    delta = arr_m - dep_m
    if delta < 0:
        delta += 24 * 60
    return float(max(delta, 15))
