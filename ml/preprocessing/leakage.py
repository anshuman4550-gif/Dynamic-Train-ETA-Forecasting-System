"""Feature/target definitions and ML leakage analysis."""

from __future__ import annotations

from dataclasses import dataclass, field

# Primary supervised learning target for Phase 3+
PRIMARY_TARGET = "future_delay_minutes"

# Secondary target — excluded from features; used only as alternate prediction objective
SECONDARY_TARGET = "predicted_eta_minutes_from_now"

# Identifier and redundant name columns — not model inputs
ID_AND_REDUNDANT_COLUMNS = [
    "record_id",
    "train_name",
    "current_station_name",
    "next_station_name",
]

# Columns that encode the target or post-prediction outcomes (data leakage)
LEAKAGE_COLUMNS = [
    "future_delay_minutes",
    "predicted_eta_minutes_from_now",
]

# Valid input features for station-level ETA delay prediction
FEATURE_COLUMNS = [
    "train_number",
    "current_station",
    "next_station",
    "station_sequence",
    "current_delay_minutes",
    "current_speed_kmph",
    "distance_to_next_station_km",
    "historical_section_delay_minutes",
    "historical_average_speed_kmph",
    "station_dwell_minutes",
    "congestion_level",
    "weather_condition",
    "speed_restriction",
    "unscheduled_stop",
    "preceding_train_delay_minutes",
    "remaining_scheduled_minutes",
]


@dataclass
class LeakageReport:
    """Documents feature selection and exclusion rationale."""

    primary_target: str = PRIMARY_TARGET
    secondary_target: str = SECONDARY_TARGET
    feature_columns: list[str] = field(default_factory=lambda: list(FEATURE_COLUMNS))
    excluded_columns: list[str] = field(default_factory=list)
    exclusion_reasons: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.excluded_columns:
            self.excluded_columns = list(
                dict.fromkeys(ID_AND_REDUNDANT_COLUMNS + LEAKAGE_COLUMNS)
            )
        if not self.exclusion_reasons:
            self.exclusion_reasons = {
                "record_id": "Unique row identifier — no predictive value; causes overfitting.",
                "train_name": "Redundant with train_number; high cardinality text.",
                "current_station_name": "Redundant with current_station code.",
                "next_station_name": "Redundant with next_station code.",
                "future_delay_minutes": "Primary target — delay at next/upcoming station outcome.",
                "predicted_eta_minutes_from_now": (
                    "Post-prediction outcome field. Strongly derived from "
                    "remaining_scheduled_minutes + future_delay_minutes (MAE ≈ 4 min on synthetic data). "
                    "Using it as input would leak target information."
                ),
            }


LEAKAGE_REPORT = LeakageReport()
