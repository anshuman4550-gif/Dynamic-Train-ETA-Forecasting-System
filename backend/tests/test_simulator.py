"""Tests for the real-time train simulator."""

from __future__ import annotations

import pytest

from simulator.config import SimulatorConfig
from simulator.event_generator import EventGenerator, OperationalState, SimulatedEventType
from simulator.train_simulator import TrainSimulator, TrainStateUpdate


REQUIRED_FIELDS = {
    "timestamp",
    "train_id",
    "latitude",
    "longitude",
    "speed",
    "current_station",
    "next_station",
    "current_delay_minutes",
    "congestion_level",
    "weather_condition",
    "event_type",
}


def test_config_validation() -> None:
    with pytest.raises(ValueError):
        SimulatorConfig(update_interval_seconds=0)
    with pytest.raises(ValueError):
        SimulatorConfig(event_probability=1.5)


def test_simulator_loads_route_from_schedules() -> None:
    sim = TrainSimulator(SimulatorConfig(train_id=12301, max_updates=1))
    assert sim.route_stations[0] == "PNBE"
    assert len(sim.route_stations) >= 2


def test_simulator_invalid_train_rejected() -> None:
    with pytest.raises(ValueError, match="No route found"):
        TrainSimulator(SimulatorConfig(train_id=99999))


def test_simulator_produces_required_fields() -> None:
    sim = TrainSimulator(
        SimulatorConfig(train_id=12301, max_updates=5, random_seed=123)
    )
    updates = sim.collect_updates()
    assert len(updates) == 5
    for u in updates:
        assert isinstance(u, TrainStateUpdate)
        assert set(u.to_dict().keys()) >= REQUIRED_FIELDS | {"data_source"}
        assert u.data_source == "SIMULATED"
        assert u.train_id == 12301
        assert -90 <= u.latitude <= 90
        assert -180 <= u.longitude <= 180
        assert u.speed >= 0
        assert u.current_delay_minutes >= 0


def test_simulator_uses_route_stations() -> None:
    sim = TrainSimulator(SimulatorConfig(train_id=12301, max_updates=3))
    route = set(sim.route_stations)
    for u in sim.collect_updates():
        assert u.current_station in route
        assert u.next_station in route


def test_configurable_update_interval_and_event_probability() -> None:
    cfg = SimulatorConfig(
        train_id=12301,
        update_interval_seconds=60.0,
        event_probability=0.0,
        max_updates=3,
        random_seed=1,
    )
    sim = TrainSimulator(cfg)
    updates = sim.collect_updates()
    assert len(updates) == 3
    # With event_probability=0, only movement/normal events
    assert all(u.event_type in {"movement", "normal"} for u in updates)


def test_event_generator_applies_all_event_types() -> None:
    gen = EventGenerator(event_probability=1.0, random_seed=42)
    state = OperationalState()
    seen: set[str] = set()

    for event_type in SimulatedEventType:
        if event_type == SimulatedEventType.NORMAL:
            continue
        s = OperationalState()
        result = gen.apply_event(s, event_type)
        seen.add(result.event_type.value)
        assert result.source == "simulated"

    assert "congestion" in seen
    assert "speed_restriction" in seen
    assert "unscheduled_stop" in seen


def test_delay_increases_with_congestion_event() -> None:
    gen = EventGenerator(random_seed=0)
    state = OperationalState(current_delay_minutes=5.0, speed_kmph=80.0)
    gen.apply_event(state, SimulatedEventType.CONGESTION)
    assert state.current_delay_minutes > 5.0
    assert state.congestion_level in {"Medium", "High"}


def test_congestion_cleared_resets_level() -> None:
    gen = EventGenerator(random_seed=0)
    state = OperationalState(congestion_level="High")
    gen.apply_event(state, SimulatedEventType.CONGESTION_CLEARED)
    assert state.congestion_level == "Low"


def test_position_changes_over_updates() -> None:
    sim = TrainSimulator(
        SimulatorConfig(train_id=12301, max_updates=10, random_seed=99)
    )
    updates = sim.collect_updates()
    positions = {(u.latitude, u.longitude) for u in updates}
    assert len(positions) > 1
