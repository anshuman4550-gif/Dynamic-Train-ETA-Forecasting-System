"""Dataset inspection utilities — read-only, never modifies raw files."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from ml.preprocessing.paths import RAW_DATA_DIR, SUPPORTED_EXTENSIONS
from ml.preprocessing.schema import classify_raw_columns


@dataclass
class ColumnStats:
    """Per-column inspection statistics."""

    name: str
    dtype: str
    missing_count: int
    missing_pct: float
    unique_count: int | None = None
    sample_values: list[Any] = field(default_factory=list)


@dataclass
class FileInspectionReport:
    """Structured inspection report for one raw data file."""

    filename: str
    filepath: str
    file_size_bytes: int
    file_size_human: str
    row_count: int
    column_count: int
    columns: list[str]
    column_stats: list[ColumnStats]
    duplicate_rows: int
    duplicate_pct: float
    unique_train_identifiers: int | None
    unique_stations: int | None
    train_id_column_used: str | None
    station_id_column_used: str | None
    datetime_fields: list[str]
    delay_fields: list[str]
    schedule_fields: list[str]
    train_id_candidates: list[str]
    station_id_candidates: list[str]
    read_error: str | None = None


@dataclass
class InspectionSummary:
    """Aggregate inspection across all raw files."""

    inspected_at: str
    raw_data_dir: str
    file_count: int
    files: list[FileInspectionReport]
    status: str
    message: str


def _human_size(num_bytes: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if num_bytes < 1024:
            return f"{num_bytes:.1f} {unit}"
        num_bytes //= 1024
    return f"{num_bytes:.1f} TB"


def discover_raw_files(raw_dir: Path | None = None) -> list[Path]:
    """Return supported data files in raw directory (excluding dotfiles)."""

    directory = raw_dir or RAW_DATA_DIR
    if not directory.exists():
        return []
    return sorted(
        p
        for p in directory.iterdir()
        if p.is_file()
        and not p.name.startswith(".")
        and p.suffix.lower() in SUPPORTED_EXTENSIONS
    )


def _load_dataframe(path: Path) -> pd.DataFrame:
    ext = path.suffix.lower()
    if ext == ".csv":
        return pd.read_csv(path, low_memory=False)
    if ext == ".parquet":
        return pd.read_parquet(path)
    if ext in {".xlsx", ".xls"}:
        return pd.read_excel(path)
    if ext == ".json":
        return pd.read_json(path)
    raise ValueError(f"Unsupported extension: {ext}")


def _pick_id_column(candidates: list[str], columns: list[str]) -> str | None:
    if not candidates:
        return None
    for col in candidates:
        if col in columns:
            return col
    return candidates[0] if candidates else None


def inspect_file(path: Path) -> FileInspectionReport:
    """Inspect a single raw dataset file without modifying it."""

    size_bytes = path.stat().st_size
    base = FileInspectionReport(
        filename=path.name,
        filepath=str(path),
        file_size_bytes=size_bytes,
        file_size_human=_human_size(size_bytes),
        row_count=0,
        column_count=0,
        columns=[],
        column_stats=[],
        duplicate_rows=0,
        duplicate_pct=0.0,
        unique_train_identifiers=None,
        unique_stations=None,
        train_id_column_used=None,
        station_id_column_used=None,
        datetime_fields=[],
        delay_fields=[],
        schedule_fields=[],
        train_id_candidates=[],
        station_id_candidates=[],
    )

    try:
        df = _load_dataframe(path)
    except Exception as exc:
        base.read_error = str(exc)
        return base

    row_count = len(df)
    columns = [str(c) for c in df.columns.tolist()]
    classified = classify_raw_columns(columns)

    column_stats: list[ColumnStats] = []
    for col in columns:
        series = df[col]
        missing = int(series.isna().sum())
        missing_pct = round(100.0 * missing / row_count, 2) if row_count else 0.0
        unique_count = int(series.nunique(dropna=True))
        samples = series.dropna().head(3).tolist()
        column_stats.append(
            ColumnStats(
                name=col,
                dtype=str(series.dtype),
                missing_count=missing,
                missing_pct=missing_pct,
                unique_count=unique_count,
                sample_values=samples,
            )
        )

    duplicate_rows = int(df.duplicated().sum())
    duplicate_pct = round(100.0 * duplicate_rows / row_count, 2) if row_count else 0.0

    train_col = _pick_id_column(classified["train_id_candidates"], columns)
    station_col = _pick_id_column(classified["station_id_candidates"], columns)

    unique_trains = int(df[train_col].nunique(dropna=True)) if train_col and train_col in df else None
    unique_stations = int(df[station_col].nunique(dropna=True)) if station_col and station_col in df else None

    return FileInspectionReport(
        filename=path.name,
        filepath=str(path),
        file_size_bytes=size_bytes,
        file_size_human=_human_size(size_bytes),
        row_count=row_count,
        column_count=len(columns),
        columns=columns,
        column_stats=column_stats,
        duplicate_rows=duplicate_rows,
        duplicate_pct=duplicate_pct,
        unique_train_identifiers=unique_trains,
        unique_stations=unique_stations,
        train_id_column_used=train_col,
        station_id_column_used=station_col,
        datetime_fields=classified["datetime_fields"],
        delay_fields=classified["delay_fields"],
        schedule_fields=classified["schedule_fields"],
        train_id_candidates=classified["train_id_candidates"],
        station_id_candidates=classified["station_id_candidates"],
    )


def run_inspection(raw_dir: Path | None = None) -> InspectionSummary:
    """Inspect all raw data files and return structured summary."""

    directory = raw_dir or RAW_DATA_DIR
    files = discover_raw_files(directory)

    if not files:
        return InspectionSummary(
            inspected_at=datetime.now(timezone.utc).isoformat(),
            raw_data_dir=str(directory),
            file_count=0,
            files=[],
            status="no_data",
            message=(
                "No supported dataset files found in data/raw/. "
                f"Expected extensions: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
            ),
        )

    reports = [inspect_file(path) for path in files]
    errors = [r for r in reports if r.read_error]
    status = "error" if errors else "ok"
    message = f"Inspected {len(reports)} file(s)."
    if errors:
        message += f" {len(errors)} file(s) failed to read."

    return InspectionSummary(
        inspected_at=datetime.now(timezone.utc).isoformat(),
        raw_data_dir=str(directory),
        file_count=len(reports),
        files=reports,
        status=status,
        message=message,
    )


def inspection_to_dict(summary: InspectionSummary) -> dict[str, Any]:
    """Convert inspection summary to JSON-serializable dict."""

    return asdict(summary)


def save_inspection_report(summary: InspectionSummary, output_path: Path) -> None:
    """Write inspection report JSON to processed data directory."""

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(inspection_to_dict(summary), f, indent=2, default=str)
