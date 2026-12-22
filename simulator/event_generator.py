"""
Operational event generation for the train simulator.

Events are SIMULATED for demonstration — not real railway telemetry.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class SimulatedEventType(str, Enum):
    """Event types emitted by the simulator."""

    NORMAL = "normal"
    CONGESTION = "congestion"
    SPEED_RESTRICTION = "speed_restriction"
    UNSCHEDULED_STOP = "unscheduled_stop"
    WEATHER_DETERIORATION = "weather_deterioration"
    CONGESTION_CLEARED = "congestion_cleared"
    MOVEMENT = "movement"  # routine progress tick with no disruption


WEATHER_LEVELS = ["Clear", "Cloudy", "Fog", "Rain", "Heavy Rain"]
CONGESTION_LEVELS = ["Low", "Medium", "High"]


@dataclass
class OperationalState:
    """Mutable operational conditions for one simulated train."""

    congestion_level: str = "Low"
    weather_condition: str = "Clear"
    speed_restriction: bool = False
    unscheduled_stop: bool = False
    current_delay_minutes: float = 0.0
    speed_kmph: float = 85.0
    active_event: SimulatedEventType = SimulatedEventType.NORMAL


@dataclass
class EventResult:
    """Outcome of applying a simulated event."""

    event_type: SimulatedEventType
    source: str = "simulated"
    description: str = ""
    state_changes: dict[str, Any] = field(default_factory=dict)


class EventGenerator:
    """Randomly generates simulated operational events."""

    def __init__(
        self,
        event_probability: float = 0.15,
        random_seed: int | None = 42,
    ) -> None:
        self.event_probability = event_probability
        self._rng = random.Random(random_seed)

    def maybe_generate_event(self, state: OperationalState) -> EventResult:
        """
        Possibly generate a disruption event; otherwise return movement/normal tick.

        Congestion cleared only fires when congestion is Medium/High.
        """
        if self._rng.random() > self.event_probability:
            return EventResult(
                event_type=SimulatedEventType.MOVEMENT,
                description="Routine movement update",
            )

        eligible = [
            SimulatedEventType.CONGESTION,
            SimulatedEventType.SPEED_RESTRICTION,
            SimulatedEventType.UNSCHEDULED_STOP,
            SimulatedEventType.WEATHER_DETERIORATION,
        ]
        if state.congestion_level in {"Medium", "High"}:
            eligible.append(SimulatedEventType.CONGESTION_CLEARED)

        event_type = self._rng.choice(eligible)
        return self.apply_event(state, event_type)

    def apply_event(
        self,
        state: OperationalState,
        event_type: SimulatedEventType,
    ) -> EventResult:
        """Apply event to operational state and return audit record."""
        changes: dict[str, Any] = {}

        if event_type == SimulatedEventType.CONGESTION:
            state.congestion_level = self._rng.choice(["Medium", "High"])
            state.current_delay_minutes += self._rng.uniform(2.0, 8.0)
            state.speed_kmph *= self._rng.uniform(0.6, 0.85)
            changes = {
                "congestion_level": state.congestion_level,
                "delay_added": True,
                "speed_reduced": True,
            }

        elif event_type == SimulatedEventType.CONGESTION_CLEARED:
            state.congestion_level = "Low"
            state.speed_kmph = min(state.speed_kmph * 1.1, 125.0)
            changes = {"congestion_level": "Low"}

        elif event_type == SimulatedEventType.SPEED_RESTRICTION:
            state.speed_restriction = True
            state.speed_kmph = max(30.0, state.speed_kmph * self._rng.uniform(0.5, 0.75))
            state.current_delay_minutes += self._rng.uniform(3.0, 10.0)
            changes = {"speed_restriction": True, "speed_kmph": state.speed_kmph}

        elif event_type == SimulatedEventType.UNSCHEDULED_STOP:
            state.unscheduled_stop = True
            state.speed_kmph = 0.0
            state.current_delay_minutes += self._rng.uniform(5.0, 15.0)
            changes = {"unscheduled_stop": True, "speed_kmph": 0.0}

        elif event_type == SimulatedEventType.WEATHER_DETERIORATION:
            worse_options = [w for w in WEATHER_LEVELS if w != state.weather_condition]
            state.weather_condition = self._rng.choice(worse_options or WEATHER_LEVELS)
            state.speed_kmph *= self._rng.uniform(0.75, 0.95)
            state.current_delay_minutes += self._rng.uniform(1.0, 5.0)
            changes = {"weather_condition": state.weather_condition}

        elif event_type in {SimulatedEventType.NORMAL, SimulatedEventType.MOVEMENT}:
            state.speed_restriction = False
            state.unscheduled_stop = False
            if state.congestion_level == "Low":
                state.speed_kmph = min(state.speed_kmph * 1.02, 125.0)

        state.active_event = event_type
        state.speed_kmph = max(0.0, round(state.speed_kmph, 1))
        state.current_delay_minutes = max(0.0, round(state.current_delay_minutes, 1))

        return EventResult(
            event_type=event_type,
            description=f"Simulated event: {event_type.value}",
            state_changes=changes,
        )
