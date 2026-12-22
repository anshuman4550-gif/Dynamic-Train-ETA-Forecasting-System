"""
SIH26028 real-time train simulator.

DEMONSTRATION/SIMULATION only — not an official Indian Railways live feed.
"""

from simulator.config import SimulatorConfig
from simulator.event_generator import EventGenerator, OperationalState, SimulatedEventType
from simulator.train_simulator import TrainSimulator, TrainStateUpdate

__all__ = [
    "SimulatorConfig",
    "EventGenerator",
    "OperationalState",
    "SimulatedEventType",
    "TrainSimulator",
    "TrainStateUpdate",
]
