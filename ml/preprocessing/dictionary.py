"""Generate docs/data_dictionary.md from inspection and mapping artifacts."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ml.preprocessing.mapping import SchemaMappingDocument
from ml.preprocessing.schema import INTERNAL_SCHEMA, FieldCategory, InternalFieldSpec


def _category_label(spec: InternalFieldSpec, mapped: bool) -> str:
    if not mapped:
        if spec.category in (FieldCategory.OPERATIONAL,):
            return FieldCategory.SIMULATED.value
        if spec.category == FieldCategory.DERIVED:
            return FieldCategory.DERIVED.value
        return FieldCategory.MISSING.value
    if spec.category == FieldCategory.DERIVED:
        return FieldCategory.DERIVED.value
    return spec.category.value


def generate_data_dictionary_markdown(
    mapping_doc: SchemaMappingDocument,
    inspection_summary: dict[str, Any] | None = None,
) -> str:
    """Build data dictionary markdown from mapping and optional inspection stats."""

    lines: list[str] = [
        "# Data Dictionary — SIH26028 Train ETA System",
        "",
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        "",
        "## Dataset status",
        "",
    ]

    if not mapping_doc.source_files:
        lines.extend(
            [
                "**No raw dataset files were found in `data/raw/`.**",
                "",
                "Supported formats: `.csv`, `.json`, `.parquet`, `.xlsx`",
                "",
                "Until historical train running data is provided, station-level ETA prediction "
                "cannot proceed beyond schema design and pipeline scaffolding.",
                "",
            ]
        )
    else:
        lines.append(f"Source file(s): {', '.join(f'`{f}`' for f in mapping_doc.source_files)}")
        lines.append("")

    # Gap analysis
    lines.extend(
        [
            "## SIH26028 feature availability",
            "",
            "| Internal field | Required for station ETA | Status |",
            "|----------------|--------------------------|--------|",
        ]
    )

    available_set = set(mapping_doc.available_internal_fields)
    for spec in INTERNAL_SCHEMA:
        if spec.internal_name in available_set:
            status = "Available (mapped from raw)"
        elif spec.category == FieldCategory.DERIVED:
            status = "Missing in raw — can be derived later if base fields exist"
        elif spec.category == FieldCategory.OPERATIONAL:
            status = "Missing — requires operational feed or simulator (Phase 7)"
        else:
            status = "**MISSING**"
        req = "Yes" if spec.required_for_station_eta else "No"
        lines.append(f"| `{spec.internal_name}` | {req} | {status} |")

    lines.extend(["", "## Column dictionary", ""])

    if not mapping_doc.source_files:
        lines.extend(
            [
                "No original columns to document. Place datasets in `data/raw/` and re-run:",
                "",
                "```bash",
                "python -m ml.preprocessing.pipeline",
                "```",
                "",
            ]
        )
    else:
        lines.extend(
            [
                "| Original column | Internal column | Meaning | Data type | Missing % | ETA useful | Category |",
                "|-----------------|-----------------|---------|-----------|-----------|------------|----------|",
            ]
        )

        # Build lookup from inspection for missing percentages
        missing_pct: dict[str, float | None] = {}
        dtype_map: dict[str, str] = {}
        if inspection_summary and inspection_summary.get("files"):
            for file_report in inspection_summary["files"]:
                for col_stat in file_report.get("column_stats", []):
                    missing_pct[col_stat["name"]] = col_stat.get("missing_pct")
                    dtype_map[col_stat["name"]] = col_stat.get("dtype", "unknown")

        spec_by_internal = {s.internal_name: s for s in INTERNAL_SCHEMA}

        for mapping in mapping_doc.column_mappings:
            spec = spec_by_internal.get(mapping.internal_column)
            if spec is None:
                continue

            original = f"`{mapping.original_column}`" if mapping.original_column else "*not in raw data*"
            internal = f"`{mapping.internal_column}`"
            meaning = spec.meaning
            if mapping.original_column and mapping.original_column in dtype_map:
                dtype = dtype_map[mapping.original_column]
                miss = missing_pct.get(mapping.original_column)
                miss_str = f"{miss}%" if miss is not None else "N/A"
            else:
                dtype = spec.expected_dtype
                miss_str = "100%" if mapping.original_column is None else "N/A"

            eta = spec.eta_usefulness.value
            mapped = mapping.original_column is not None
            category = _category_label(spec, mapped)
            lines.append(
                f"| {original} | {internal} | {meaning} | {dtype} | {miss_str} | {eta} | {category} |"
            )

    # Insufficiency section
    lines.extend(["", "## Sufficiency for station-level ETA prediction", ""])

    if mapping_doc.missing_required_for_eta:
        lines.append(
            "The current dataset **does not provide** the following fields required for "
            "station-level ETA prediction:"
        )
        lines.append("")
        for field_name in mapping_doc.missing_required_for_eta:
            spec = next(s for s in INTERNAL_SCHEMA if s.internal_name == field_name)
            lines.append(f"- **`{field_name}`** — {spec.meaning}")
        lines.extend(
            [
                "",
                "### Why these fields matter",
                "",
                "| Missing field | Impact on ETA system |",
                "|---------------|----------------------|",
                "| `train_id` | Cannot track a train across stations or recalculate ETA on events |",
                "| `station_id` | Cannot identify which stop the prediction applies to |",
                "| `station_sequence` | Cannot order upcoming stations or propagate delay along route |",
                "| `scheduled_arrival` / `scheduled_departure` | No timetable baseline for ETA |",
                "| `actual_arrival` | No ground truth for delay calculation or model training |",
                "| `current_delay` | Cannot seed dynamic forecast without actual vs scheduled times |",
                "",
                "**Action required:** Obtain historical train running records (station-level, with "
                "scheduled and actual times) and place them in `data/raw/`, then re-run Phase 2.",
                "",
            ]
        )
    else:
        lines.append(
            "All required fields for station-level ETA appear mapped. Proceed to Phase 3 baseline ETA."
        )
        lines.append("")

    if inspection_summary and inspection_summary.get("files"):
        lines.extend(["## Raw file inspection summary", ""])
        for file_report in inspection_summary["files"]:
            lines.extend(
                [
                    f"### `{file_report['filename']}`",
                    "",
                    f"- **Size:** {file_report['file_size_human']} ({file_report['file_size_bytes']} bytes)",
                    f"- **Rows:** {file_report['row_count']:,}",
                    f"- **Columns:** {file_report['column_count']}",
                    f"- **Duplicate rows:** {file_report['duplicate_rows']:,} ({file_report['duplicate_pct']}%)",
                    f"- **Unique train IDs:** {file_report.get('unique_train_identifiers', 'N/A')}",
                    f"- **Unique stations:** {file_report.get('unique_stations', 'N/A')}",
                    f"- **Datetime fields (detected):** {', '.join(file_report.get('datetime_fields', [])) or 'none'}",
                    f"- **Delay fields (detected):** {', '.join(file_report.get('delay_fields', [])) or 'none'}",
                    f"- **Schedule fields (detected):** {', '.join(file_report.get('schedule_fields', [])) or 'none'}",
                    "",
                ]
            )
            if file_report.get("read_error"):
                lines.append(f"- **Read error:** {file_report['read_error']}")
                lines.append("")

    lines.extend(
        [
            "## Cleaning policy reference",
            "",
            "See [`ml/preprocessing/cleaning_decisions.md`](../ml/preprocessing/cleaning_decisions.md) "
            "for documented cleaning rules.",
            "",
        ]
    )

    return "\n".join(lines)


def write_data_dictionary(
    mapping_doc: SchemaMappingDocument,
    output_path: Path,
    inspection_summary: dict[str, Any] | None = None,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    content = generate_data_dictionary_markdown(mapping_doc, inspection_summary)
    output_path.write_text(content, encoding="utf-8")
