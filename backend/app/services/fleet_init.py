"""Initialize varied simulated fleet states for demonstration."""

from __future__ import annotations

from app.services.forecast_service import build_train_state
from app.services.metadata_service import get_route_segment, list_trains
from app.services.state_store import train_state_store

# Varied initial delays/positions — not live IR telemetry
FLEET_PROFILES: dict[int, dict] = {
    12301: {"segment_index": 2, "current_delay_minutes": 8.0, "congestion_level": "Low", "current_speed_kmph": 78},
    12302: {"segment_index": 1, "current_delay_minutes": 4.0, "congestion_level": "Low", "current_speed_kmph": 92},
    12303: {"segment_index": 3, "current_delay_minutes": 12.0, "congestion_level": "Medium", "current_speed_kmph": 65},
    12304: {"segment_index": 0, "current_delay_minutes": 0.0, "congestion_level": "Low", "current_speed_kmph": 85},
    12305: {"segment_index": 4, "current_delay_minutes": 18.0, "congestion_level": "High", "current_speed_kmph": 55},
    12501: {"segment_index": 1, "current_delay_minutes": 6.0, "congestion_level": "Low", "current_speed_kmph": 80},
    12502: {"segment_index": 2, "current_delay_minutes": 25.0, "congestion_level": "High", "current_speed_kmph": 45},
    12601: {"segment_index": 3, "current_delay_minutes": 10.0, "congestion_level": "Medium", "current_speed_kmph": 70},
    12701: {"segment_index": 1, "current_delay_minutes": 15.0, "congestion_level": "Medium", "current_speed_kmph": 60},
    12801: {"segment_index": 0, "current_delay_minutes": 2.0, "congestion_level": "Low", "current_speed_kmph": 88},
}


def initialize_fleet_states(force: bool = False) -> None:
    """Seed in-memory store with differentiated fleet states."""
    for train in list_trains():
        train_id = train["train_id"]
        if not force and train_state_store.get_state(train_id):
            continue

        profile = FLEET_PROFILES.get(
            train_id,
            {"segment_index": 0, "current_delay_minutes": 5.0, "congestion_level": "Low", "current_speed_kmph": 85},
        )
        segment = get_route_segment(train_id, profile["segment_index"])
        state = build_train_state(
            train_id,
            overrides={
                **segment,
                "current_delay_minutes": profile["current_delay_minutes"],
                "congestion_level": profile["congestion_level"],
                "current_speed_kmph": profile["current_speed_kmph"],
            },
        )
        train_state_store.set_state(train_id, state.__dict__)
