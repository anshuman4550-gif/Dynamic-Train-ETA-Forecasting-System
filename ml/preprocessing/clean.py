"""
Data cleaning functions for train movement records.

Cleaning decisions are documented in ml/preprocessing/cleaning_decisions.md.
Raw files are never modified — output is written to data/processed/ only.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd

from ml.preprocessing.mapping import ColumnMapping, SchemaMappingDocument

logger = logging.getLogger(__name__)


@dataclass
class CleaningReport:
    """Audit trail for cleaning operations."""

    input_rows: int = 0
    output_rows: int = 0
    rows_removed_exact_duplicates: int = 0
    rows_flagged_impossible_delay: int = 0
    columns_preserved: list[str] = field(default_factory=list)
    columns_dropped_unmapped: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    actions: list[str] = field(default_factory=list)


def _apply_column_mapping(df: pd.DataFrame, mappings: list[ColumnMapping]) -> pd.DataFrame:
    """Rename mapped columns to internal names; keep unmapped raw columns with prefix."""

    rename_map: dict[str, str] = {}
    mapped_raw: set[str] = set()

    for mapping in mappings:
        if mapping.original_column and mapping.original_column in df.columns:
            rename_map[mapping.original_column] = mapping.internal_column
            mapped_raw.add(mapping.original_column)

    result = df.rename(columns=rename_map)

    # Preserve unmapped raw columns rather than silently dropping them.
    unmapped = [c for c in df.columns if c not in mapped_raw]
    for col in unmapped:
        raw_col_name = f"raw__{col}"
        if col in result.columns and raw_col_name not in result.columns:
            result = result.rename(columns={col: raw_col_name})

    return result


def _parse_datetime_columns(df: pd.DataFrame, datetime_cols: list[str]) -> tuple[pd.DataFrame, list[str]]:
    """Parse known datetime columns; invalid values become NaT (not silently filled)."""

    actions: list[str] = []
    for col in datetime_cols:
        if col not in df.columns:
            continue
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            continue
        parsed = pd.to_datetime(df[col], errors="coerce", utc=False)
        invalid = int(parsed.isna().sum() - df[col].isna().sum())
        if invalid > 0:
            actions.append(f"Column '{col}': {invalid} values could not be parsed as datetime → NaT.")
        df[col] = parsed
    return df, actions


def _compute_delay_minutes(
    actual: pd.Series,
    scheduled: pd.Series,
) -> pd.Series:
    """Delay in minutes = actual - scheduled (negative means early arrival)."""

    delta = actual - scheduled
    return delta.dt.total_seconds() / 60.0


def _flag_impossible_values(df: pd.DataFrame) -> tuple[pd.DataFrame, int, list[str]]:
    """
    Flag suspicious values without dropping rows.

    - Negative delays are allowed (early arrival) but flagged if magnitude > 60 min early.
    - Speed < 0 is impossible.
    - station_sequence < 1 is impossible.
    """

    warnings: list[str] = []
    flag_count = 0
    df = df.copy()

    if "current_delay" in df.columns:
        extreme_early = df["current_delay"] < -60
        count = int(extreme_early.sum())
        if count:
            warnings.append(
                f"Flagged {count} rows with current_delay < -60 min (very early arrival)."
            )
            df.loc[extreme_early, "_flag_extreme_early"] = True
            flag_count += count

    if "speed" in df.columns:
        bad_speed = df["speed"] < 0
        count = int(bad_speed.sum())
        if count:
            warnings.append(f"Flagged {count} rows with negative speed (impossible).")
            df.loc[bad_speed, "_flag_negative_speed"] = True
            flag_count += count

    if "station_sequence" in df.columns:
        bad_seq = df["station_sequence"] < 1
        count = int(bad_seq.sum())
        if count:
            warnings.append(f"Flagged {count} rows with station_sequence < 1 (impossible).")
            df.loc[bad_seq, "_flag_bad_sequence"] = True
            flag_count += count

    return df, flag_count, warnings


def clean_dataframe(
    df: pd.DataFrame,
    mapping_doc: SchemaMappingDocument,
    source_filename: str,
) -> tuple[pd.DataFrame, CleaningReport]:
    """
    Clean one dataframe according to schema mapping.

    Does not randomly impute operational values.
    """

    report = CleaningReport(input_rows=len(df))
    report.actions.append(f"Cleaning source file: {source_filename}")

    file_mappings = [
        m for m in mapping_doc.column_mappings
        if m.source_file in (source_filename, None) or m.original_column in df.columns
    ]

    mapped = _apply_column_mapping(df, file_mappings)
    report.columns_preserved = list(mapped.columns)
    report.columns_dropped_unmapped = []

    datetime_candidates = [
        m.internal_column
        for m in file_mappings
        if m.internal_column
        in {
            "scheduled_arrival",
            "scheduled_departure",
            "actual_arrival",
            "actual_departure",
            "timestamp",
        }
        and m.original_column is not None
    ]
    mapped, dt_actions = _parse_datetime_columns(mapped, datetime_candidates)
    report.actions.extend(dt_actions)

    # Derive current_delay only when both actual and scheduled arrival exist.
    if (
        "current_delay" not in mapped.columns
        and "actual_arrival" in mapped.columns
        and "scheduled_arrival" in mapped.columns
    ):
        mapped["current_delay"] = _compute_delay_minutes(
            mapped["actual_arrival"],
            mapped["scheduled_arrival"],
        )
        report.actions.append(
            "Derived 'current_delay' from actual_arrival - scheduled_arrival (minutes)."
        )

    before = len(mapped)
    mapped = mapped.drop_duplicates()
    removed = before - len(mapped)
    report.rows_removed_exact_duplicates = removed
    if removed:
        report.actions.append(f"Removed {removed} exact duplicate rows.")

    mapped, flag_count, flag_warnings = _flag_impossible_values(mapped)
    report.rows_flagged_impossible_delay = flag_count
    report.warnings.extend(flag_warnings)

    report.output_rows = len(mapped)
    return mapped, report
