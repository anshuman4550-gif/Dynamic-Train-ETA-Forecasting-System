"""Configuration for the SIH26028 train movement simulator."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class SimulatorConfig:
    """
    Simulator configuration.

    All output is DEMONSTRATION/SIMULATION data — not an official Indian Railways live feed.
    """

    train_id: int = 12301
    update_interval_seconds: float = 30.0
    event_probability: float = 0.15
    cruise_speed_kmph: float = 85.0
    initial_delay_minutes: float = 0.0
    random_seed: int = 42
    max_updates: int | None = None  # None = run until route completes

    def __post_init__(self) -> None:
        if self.update_interval_seconds <= 0:
            raise ValueError("update_interval_seconds must be positive")
        if not 0.0 <= self.event_probability <= 1.0:
            raise ValueError("event_probability must be between 0 and 1")
        if self.cruise_speed_kmph <= 0:
            raise ValueError("cruise_speed_kmph must be positive")

    @property
    def data_source_label(self) -> str:
        return "SIMULATED — not official Indian Railways live feed"
