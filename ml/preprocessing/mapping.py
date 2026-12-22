"""Column mapping from raw datasets to internal schema."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from ml.preprocessing.schema import INTERNAL_SCHEMA, FieldCategory, InternalFieldSpec


@dataclass
class ColumnMapping:
    """Maps one raw column to an internal field."""

    original_column: str | None
    internal_column: str
    source_file: str | None = None
    mapping_method: str = "unmapped"
    notes: str = ""


@dataclass
class SchemaMappingDocument:
    """Persisted schema mapping and gap analysis."""

    status: str
    source_files: list[str] = field(default_factory=list)
    column_mappings: list[ColumnMapping] = field(default_factory=list)
    available_internal_fields: list[str] = field(default_factory=list)
    missing_internal_fields: list[str] = field(default_factory=list)
    missing_required_for_eta: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def build_unmapped_document(
    source_files: list[str] | None = None,
    status: str = "no_raw_data",
) -> SchemaMappingDocument:
    """Create mapping document when no raw columns are available to map."""

    all_internal = [f.internal_name for f in INTERNAL_SCHEMA]
    required_missing = [f.internal_name for f in INTERNAL_SCHEMA if f.required_for_station_eta]

    return SchemaMappingDocument(
        status=status,
        source_files=source_files or [],
        column_mappings=[
            ColumnMapping(
                original_column=None,
                internal_column=spec.internal_name,
                mapping_method="unmapped",
                notes="No raw dataset available to map this field.",
            )
            for spec in INTERNAL_SCHEMA
        ],
        available_internal_fields=[],
        missing_internal_fields=all_internal,
        missing_required_for_eta=required_missing,
        notes=[
            "No raw data files were found in data/raw/.",
            "Column mappings cannot be inferred until datasets are provided.",
        ],
    )


def suggest_mappings(
    source_file: str,
    raw_columns: list[str],
) -> list[ColumnMapping]:
    """
    Suggest column mappings using exact and keyword matching.

    Does not rename or modify data — suggestions only.
    """

    normalized = {col: col.lower().replace(" ", "_") for col in raw_columns}
    suggestions: list[ColumnMapping] = []

    alias_map: dict[str, tuple[str, ...]] = {
        "train_id": ("train_id", "train_no", "train_number", "trainnum", "train_code", "trn_no", "trn"),
        "train_name": ("train_name", "trainname", "name"),
        "station_id": ("station_id", "station_code", "stn_code", "stncode", "stn"),
        "station_name": ("station_name", "stn_name", "station"),
        "station_sequence": ("station_sequence", "seq", "sequence", "stop_number", "stop_no"),
        "scheduled_arrival": ("scheduled_arrival", "sch_arrival", "sta", "scheduled_arrival_time"),
        "scheduled_departure": ("scheduled_departure", "sch_departure", "std", "scheduled_departure_time"),
        "actual_arrival": ("actual_arrival", "act_arrival", "ata", "actual_arrival_time", "arrival_time"),
        "actual_departure": ("actual_departure", "act_departure", "atd", "actual_departure_time", "departure_time"),
        "latitude": ("latitude", "lat"),
        "longitude": ("longitude", "lon", "lng"),
        "speed": ("speed", "current_speed"),
        "current_delay": ("current_delay", "delay", "delay_minutes", "delay_mins", "late_by"),
        "distance_to_next_station": ("distance_to_next_station", "distance", "km_to_next"),
        "congestion_level": ("congestion_level", "congestion"),
        "weather_condition": ("weather_condition", "weather"),
        "timestamp": ("timestamp", "record_time", "event_time", "date_time"),
    }

    used_raw: set[str] = set()

    for internal, aliases in alias_map.items():
        matched: str | None = None
        method = "unmapped"

        for raw_col, norm in normalized.items():
            if raw_col in used_raw:
                continue
            if norm in aliases or norm.replace("-", "_") in aliases:
                matched = raw_col
                method = "exact_alias"
                break

        if matched is None:
            for raw_col, norm in normalized.items():
                if raw_col in used_raw:
                    continue
                if any(alias in norm for alias in aliases):
                    matched = raw_col
                    method = "keyword_match"
                    break

        if matched:
            used_raw.add(matched)

        suggestions.append(
            ColumnMapping(
                original_column=matched,
                internal_column=internal,
                source_file=source_file,
                mapping_method=method if matched else "unmapped",
                notes="" if matched else "No matching raw column detected.",
            )
        )

    return suggestions


def build_mapping_from_inspection(
    file_reports: list[Any],
) -> SchemaMappingDocument:
    """Build schema mapping document from file inspection reports."""

    if not file_reports:
        return build_unmapped_document()

    source_files = [r.filename for r in file_reports]
    all_mappings: dict[str, ColumnMapping] = {}

    for report in file_reports:
        if report.read_error or not report.columns:
            continue
        for mapping in suggest_mappings(report.filename, report.columns):
            existing = all_mappings.get(mapping.internal_column)
            if existing is None or (existing.original_column is None and mapping.original_column):
                all_mappings[mapping.internal_column] = mapping

    mappings = list(all_mappings.values()) if all_mappings else [
        ColumnMapping(None, spec.internal_name, notes="Unreadable or empty file.")
        for spec in INTERNAL_SCHEMA
    ]

    available = [m.internal_column for m in mappings if m.original_column is not None]
    all_internal = [spec.internal_name for spec in INTERNAL_SCHEMA]
    missing = [name for name in all_internal if name not in available]
    missing_required = [
        spec.internal_name
        for spec in INTERNAL_SCHEMA
        if spec.required_for_station_eta and spec.internal_name in missing
    ]

    return SchemaMappingDocument(
        status="mapped" if available else "partial",
        source_files=source_files,
        column_mappings=mappings,
        available_internal_fields=available,
        missing_internal_fields=missing,
        missing_required_for_eta=missing_required,
        notes=["Mappings are suggestions based on column names; verify manually before cleaning."],
    )


def save_schema_mapping(document: SchemaMappingDocument, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(asdict(document), f, indent=2)


def load_schema_mapping(path: Path) -> SchemaMappingDocument:
    with path.open(encoding="utf-8") as f:
        data = json.load(f)
    return SchemaMappingDocument(
        status=data["status"],
        source_files=data.get("source_files", []),
        column_mappings=[ColumnMapping(**m) for m in data.get("column_mappings", [])],
        available_internal_fields=data.get("available_internal_fields", []),
        missing_internal_fields=data.get("missing_internal_fields", []),
        missing_required_for_eta=data.get("missing_required_for_eta", []),
        notes=data.get("notes", []),
    )
