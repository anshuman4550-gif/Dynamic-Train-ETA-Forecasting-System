"""Internal schema definitions for SIH26028 train movement records."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Literal


class FieldCategory(str, Enum):
    """How a field is sourced in the system."""

    HISTORICAL = "historical"
    SCHEDULED = "scheduled"
    OPERATIONAL = "operational"
    DERIVED = "derived"
    SIMULATED = "simulated"
    MISSING = "missing"


class EtaUsefulness(str, Enum):
    """Whether a field supports ETA prediction."""

    REQUIRED = "required"
    RECOMMENDED = "recommended"
    OPTIONAL = "optional"
    NOT_APPLICABLE = "not_applicable"


@dataclass(frozen=True)
class InternalFieldSpec:
    """Specification for one internal schema column."""

    internal_name: str
    meaning: str
    expected_dtype: str
    category: FieldCategory
    eta_usefulness: EtaUsefulness
    required_for_station_eta: bool


# SIH26028 target schema — used for gap analysis, not invented values.
INTERNAL_SCHEMA: tuple[InternalFieldSpec, ...] = (
    InternalFieldSpec(
        "train_id",
        "Unique train identifier (number or code)",
        "string",
        FieldCategory.HISTORICAL,
        EtaUsefulness.REQUIRED,
        True,
    ),
    InternalFieldSpec(
        "train_name",
        "Human-readable train name",
        "string",
        FieldCategory.HISTORICAL,
        EtaUsefulness.RECOMMENDED,
        False,
    ),
    InternalFieldSpec(
        "station_id",
        "Station identifier or code",
        "string",
        FieldCategory.HISTORICAL,
        EtaUsefulness.REQUIRED,
        True,
    ),
    InternalFieldSpec(
        "station_name",
        "Station name",
        "string",
        FieldCategory.HISTORICAL,
        EtaUsefulness.RECOMMENDED,
        False,
    ),
    InternalFieldSpec(
        "station_sequence",
        "Stop order on route (1, 2, 3, …)",
        "integer",
        FieldCategory.SCHEDULED,
        EtaUsefulness.REQUIRED,
        True,
    ),
    InternalFieldSpec(
        "scheduled_arrival",
        "Timetable planned arrival time",
        "datetime",
        FieldCategory.SCHEDULED,
        EtaUsefulness.REQUIRED,
        True,
    ),
    InternalFieldSpec(
        "scheduled_departure",
        "Timetable planned departure time",
        "datetime",
        FieldCategory.SCHEDULED,
        EtaUsefulness.REQUIRED,
        True,
    ),
    InternalFieldSpec(
        "actual_arrival",
        "Observed arrival time",
        "datetime",
        FieldCategory.HISTORICAL,
        EtaUsefulness.REQUIRED,
        True,
    ),
    InternalFieldSpec(
        "actual_departure",
        "Observed departure time",
        "datetime",
        FieldCategory.HISTORICAL,
        EtaUsefulness.RECOMMENDED,
        False,
    ),
    InternalFieldSpec(
        "latitude",
        "Station latitude for mapping",
        "float",
        FieldCategory.SCHEDULED,
        EtaUsefulness.OPTIONAL,
        False,
    ),
    InternalFieldSpec(
        "longitude",
        "Station longitude for mapping",
        "float",
        FieldCategory.SCHEDULED,
        EtaUsefulness.OPTIONAL,
        False,
    ),
    InternalFieldSpec(
        "speed",
        "Current train speed (km/h)",
        "float",
        FieldCategory.OPERATIONAL,
        EtaUsefulness.OPTIONAL,
        False,
    ),
    InternalFieldSpec(
        "current_delay",
        "Delay at current position (minutes)",
        "float",
        FieldCategory.DERIVED,
        EtaUsefulness.REQUIRED,
        True,
    ),
    InternalFieldSpec(
        "distance_to_next_station",
        "Distance to next stop (km)",
        "float",
        FieldCategory.SCHEDULED,
        EtaUsefulness.OPTIONAL,
        False,
    ),
    InternalFieldSpec(
        "historical_section_delay",
        "Average historical delay on section",
        "float",
        FieldCategory.DERIVED,
        EtaUsefulness.RECOMMENDED,
        False,
    ),
    InternalFieldSpec(
        "historical_running_time",
        "Average historical running time for section",
        "float",
        FieldCategory.DERIVED,
        EtaUsefulness.RECOMMENDED,
        False,
    ),
    InternalFieldSpec(
        "station_dwell_time",
        "Time spent at station (minutes)",
        "float",
        FieldCategory.DERIVED,
        EtaUsefulness.RECOMMENDED,
        False,
    ),
    InternalFieldSpec(
        "congestion_level",
        "Section congestion indicator",
        "float or category",
        FieldCategory.OPERATIONAL,
        EtaUsefulness.OPTIONAL,
        False,
    ),
    InternalFieldSpec(
        "weather_condition",
        "Weather category or severity",
        "category",
        FieldCategory.OPERATIONAL,
        EtaUsefulness.OPTIONAL,
        False,
    ),
    InternalFieldSpec(
        "timestamp",
        "Record or event timestamp",
        "datetime",
        FieldCategory.HISTORICAL,
        EtaUsefulness.RECOMMENDED,
        False,
    ),
)

REQUIRED_FOR_STATION_ETA = tuple(
    f.internal_name for f in INTERNAL_SCHEMA if f.required_for_station_eta
)

# Keyword hints to detect raw column roles — used only for reporting, not renaming.
DATETIME_KEYWORDS = (
    "date",
    "time",
    "timestamp",
    "arrival",
    "departure",
    "sta",
    "std",
    "eta",
    "atd",
    "ata",
)
DELAY_KEYWORDS = ("delay", "late", "deviation", "lag", "minutes_late")
SCHEDULE_KEYWORDS = ("scheduled", "schedule", "planned", "timetable", "sta", "std")
TRAIN_ID_KEYWORDS = ("train_id", "train_no", "train_number", "trainnum", "train_code", "trn")
STATION_ID_KEYWORDS = ("station_id", "station_code", "stn_code", "stncode", "station")


def classify_raw_columns(columns: list[str]) -> dict[str, list[str]]:
    """Classify raw column names by likely role using keyword matching."""

    normalized = {col: col.lower().replace(" ", "_") for col in columns}
    result: dict[str, list[str]] = {
        "datetime_fields": [],
        "delay_fields": [],
        "schedule_fields": [],
        "train_id_candidates": [],
        "station_id_candidates": [],
    }

    for original, norm in normalized.items():
        if any(k in norm for k in DATETIME_KEYWORDS):
            result["datetime_fields"].append(original)
        if any(k in norm for k in DELAY_KEYWORDS):
            result["delay_fields"].append(original)
        if any(k in norm for k in SCHEDULE_KEYWORDS):
            result["schedule_fields"].append(original)
        if any(k in norm for k in TRAIN_ID_KEYWORDS):
            result["train_id_candidates"].append(original)
        if any(k in norm for k in STATION_ID_KEYWORDS):
            result["station_id_candidates"].append(original)

    return result
