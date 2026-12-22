"""
Real-time train movement simulator for SIH26028.

Produces periodic SIMULATED state updates using route data from schedules.json
and station coordinates from the data package. Not an official Indian Railways feed.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterator

import pandas as pd

from simulator.config import SimulatorConfig
from simulator.event_generator import EventGenerator, OperationalState, SimulatedEventType

REPO_ROOT = Path(__file__).resolve().parents[1]
SCHEDULES_PATH = REPO_ROOT / "data" / "raw" / "schedules.json"


@dataclass
class TrainStateUpdate:
    """One simulated real-time state update."""

    timestamp: str
    train_id: int
    latitude: float
    longitude: float
    speed: float
    current_station: str
    next_station: str
    current_delay_minutes: float
    congestion_level: str
    weather_condition: str
    event_type: str
    distance_to_next_station_km: float
    remaining_scheduled_minutes: float
    data_source: str = "SIMULATED"

    def to_dict(self) -> dict:
        return asdict(self)


class TrainSimulator:
    """
    Simulates one train moving along its scheduled route.

    Interpolates GPS between stations and applies simulated operational events.
    """

    def __init__(self, config: SimulatorConfig | None = None) -> None:
        self.config = config or SimulatorConfig()
        self._route = self._load_route(self.config.train_id)
        self._event_gen = EventGenerator(
            event_probability=self.config.event_probability,
            random_seed=self.config.random_seed,
        )
        self._operational = OperationalState(
            current_delay_minutes=self.config.initial_delay_minutes,
            speed_kmph=self.config.cruise_speed_kmph,
        )

    @staticmethod
    def _load_route(train_id: int) -> pd.DataFrame:
        if not SCHEDULES_PATH.exists():
            raise FileNotFoundError(f"Schedule data not found: {SCHEDULES_PATH}")

        schedules = pd.DataFrame(json.loads(SCHEDULES_PATH.read_text(encoding="utf-8")))
        route = schedules[schedules["train_number"] == train_id].sort_values(
            "station_sequence"
        )
        if route.empty:
            raise ValueError(f"No route found for train_id {train_id} in schedules.json")
        return route.reset_index(drop=True)

    @property
    def route_stations(self) -> list[str]:
        return self._route["station_code"].tolist()

    def _interpolate_position(
        self,
        seg_index: int,
        progress: float,
    ) -> tuple[float, float]:
        """Linear interpolation between current and next station coordinates."""
        current = self._route.iloc[seg_index]
        nxt = self._route.iloc[min(seg_index + 1, len(self._route) - 1)]
        p = max(0.0, min(1.0, progress))
        lat = current["latitude"] + p * (nxt["latitude"] - current["latitude"])
        lon = current["longitude"] + p * (nxt["longitude"] - current["longitude"])
        return round(float(lat), 4), round(float(lon), 4)

    def _segment_distance_km(self, seg_index: int) -> float:
        if seg_index >= len(self._route) - 1:
            return 0.0
        curr_dist = float(self._route.iloc[seg_index]["distance_from_source_km"])
        next_dist = float(self._route.iloc[seg_index + 1]["distance_from_source_km"])
        return max(next_dist - curr_dist, 1.0)

    def _remaining_scheduled_minutes(self, seg_index: int) -> float:
        total = 0.0
        for i in range(seg_index, len(self._route) - 1):
            dep = str(self._route.iloc[i]["departure"]).split(":")
            arr = str(self._route.iloc[i + 1]["arrival"]).split(":")
            dep_m = int(dep[0]) * 60 + int(dep[1])
            arr_m = int(arr[0]) * 60 + int(arr[1])
            delta = arr_m - dep_m
            if delta < 0:
                delta += 24 * 60
            total += max(delta, 15.0)
        return max(total, 10.0)

    def run(self, start_time: datetime | None = None) -> Iterator[TrainStateUpdate]:
        """
        Yield periodic simulated state updates until route completes or max_updates reached.

        Yields at each update_interval along the journey.
        """
        if start_time is None:
            start_time = datetime.now(timezone.utc).replace(microsecond=0)

        seg_index = 0
        seg_progress = 0.0
        elapsed = timedelta(0)
        update_count = 0
        interval_hours = self.config.update_interval_seconds / 3600.0

        while seg_index < len(self._route) - 1:
            if (
                self.config.max_updates is not None
                and update_count >= self.config.max_updates
            ):
                break

            event_result = self._event_gen.maybe_generate_event(self._operational)

            # Advance position unless unscheduled stop (speed=0)
            if not self._operational.unscheduled_stop:
                distance_km = self._segment_distance_km(seg_index)
                speed = max(self._operational.speed_kmph, 1.0)
                progress_delta = (speed * interval_hours) / distance_km
                seg_progress += progress_delta

                while seg_progress >= 1.0 and seg_index < len(self._route) - 2:
                    seg_progress -= 1.0
                    seg_index += 1

                seg_progress = min(seg_progress, 0.999)

            lat, lon = self._interpolate_position(seg_index, seg_progress)
            current_station = str(self._route.iloc[seg_index]["station_code"])
            next_station = str(self._route.iloc[seg_index + 1]["station_code"])

            timestamp = start_time + elapsed
            update = TrainStateUpdate(
                timestamp=timestamp.isoformat(),
                train_id=self.config.train_id,
                latitude=lat,
                longitude=lon,
                speed=self._operational.speed_kmph,
                current_station=current_station,
                next_station=next_station,
                current_delay_minutes=self._operational.current_delay_minutes,
                congestion_level=self._operational.congestion_level,
                weather_condition=self._operational.weather_condition,
                event_type=event_result.event_type.value,
                distance_to_next_station_km=self._segment_distance_km(seg_index),
                remaining_scheduled_minutes=self._remaining_scheduled_minutes(seg_index),
            )

            yield update
            elapsed += timedelta(seconds=self.config.update_interval_seconds)
            update_count += 1

            # Clear transient flags after one tick
            if self._operational.unscheduled_stop:
                self._operational.unscheduled_stop = False
                self._operational.speed_kmph = self.config.cruise_speed_kmph

    def collect_updates(self, n: int | None = None) -> list[TrainStateUpdate]:
        """Collect n updates (or max_updates from config) into a list."""
        limit = n if n is not None else self.config.max_updates
        if limit is not None:
            cfg = SimulatorConfig(**{**self.config.__dict__, "max_updates": limit})
            sim = TrainSimulator(cfg)
            return list(sim.run())
        return list(self.run())


def run_simulator_cli() -> None:
    """Print simulated updates to stdout for manual testing."""
    config = SimulatorConfig(max_updates=10)
    sim = TrainSimulator(config)
    print(f"Simulating train {config.train_id} — {config.data_source_label}\n")
    for update in sim.run():
        print(
            f"{update.timestamp} | train={update.train_id} | "
            f"{update.current_station}→{update.next_station} | "
            f"speed={update.speed} km/h delay={update.current_delay_minutes} min | "
            f"event={update.event_type} | {update.congestion_level}/{update.weather_condition}"
        )


if __name__ == "__main__":
    run_simulator_cli()
