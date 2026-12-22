"""Generate documentation markdown files from profiling and quality artifacts."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ml.preprocessing.leakage import FEATURE_COLUMNS, LEAKAGE_REPORT, PRIMARY_TARGET
from ml.preprocessing.paths import SYNTHETIC_DISCLAIMER
from ml.preprocessing.profile import PackageProfile
from ml.preprocessing.quality import QualityReport


def generate_data_profile_md(profile: PackageProfile, quality: QualityReport) -> str:
    lines = [
        "# Data Profile — SIH26028 Train ETA System",
        "",
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        "",
        "> **Disclaimer:** All datasets described here are **SYNTHETIC / SIMULATED** prototype data. "
        "They are **NOT** official Indian Railways operational data.",
        "",
        "## Package overview",
        "",
        f"- **Datasets profiled:** {len(profile.datasets)}",
        f"- **Quality issues flagged:** {quality.summary['total_issues']} "
        f"({quality.summary['errors']} errors, {quality.summary['warnings']} warnings, "
        f"{quality.summary['info']} info)",
        f"- **Raw data modified:** {quality.summary['raw_data_modified']}",
        "",
        "## Dataset relationships",
        "",
    ]
    for rel in profile.relationships:
        lines.append(f"- {rel}")

    lines.extend(["", "## Dataset summaries", ""])

    for ds in profile.datasets:
        lines.extend(
            [
                f"### `{ds.name}`",
                "",
                f"- **Purpose:** {ds.purpose}",
                f"- **Class:** {ds.data_class}",
                f"- **Path:** `{ds.filepath}`",
                f"- **Records:** {ds.row_count:,}",
                f"- **Columns:** {ds.column_count}",
                f"- **Duplicates:** {ds.duplicate_rows:,} ({ds.duplicate_pct}%)",
                "",
            ]
        )
        if ds.notes:
            lines.append("**Highlights:**")
            for n in ds.notes:
                lines.append(f"- {n}")
            lines.append("")

        lines.extend(
            [
                "| Column | Type | Missing % | Unique | Min | Max | Mean |",
                "|--------|------|-----------|--------|-----|-----|------|",
            ]
        )
        for cp in ds.column_profiles:
            mn = cp.min_value if cp.min_value is not None else "—"
            mx = cp.max_value if cp.max_value is not None else "—"
            mean = f"{cp.mean_value:.2f}" if cp.mean_value is not None else "—"
            lines.append(
                f"| `{cp.name}` | {cp.dtype} | {cp.missing_pct}% | {cp.unique_count} | {mn} | {mx} | {mean} |"
            )
        lines.append("")

    lines.extend(["## Data quality findings", ""])
    if not quality.issues:
        lines.append("No quality issues detected.")
    else:
        lines.extend(
            [
                "| Severity | Dataset | Check | Count | Message | Action |",
                "|----------|---------|-------|-------|---------|--------|",
            ]
        )
        for issue in quality.issues:
            lines.append(
                f"| {issue.severity} | `{issue.dataset}` | {issue.check} | {issue.count} | "
                f"{issue.message} | {issue.action_taken} |"
            )

    lines.extend(
        [
            "",
            "## Limitations",
            "",
            "- Data is synthetic — patterns may not reflect real Indian Railways operations.",
            "- `ir_train.csv` is **journey-level**, not station-level; use `eta_training_synthetic.csv` for station ETA.",
            "- 5 train numbers in `ir_train.csv` are absent from `trains.json` metadata (6740 rows flagged).",
            "- No authorized live operational feed — real-time fields are simulated.",
            "- `predicted_eta_minutes_from_now` is derived from schedule + future delay — excluded from ML features.",
            "",
        ]
    )
    return "\n".join(lines)


def generate_data_dictionary_md(profile: PackageProfile) -> str:
    """Build comprehensive data dictionary from profiled datasets."""

    # Field definitions keyed by (source, column)
    field_meta: dict[str, dict[str, str]] = {
        # eta_training_synthetic
        "record_id": {"meaning": "Unique station-level record identifier", "cat": "Simulated", "eta": "No", "target": "No"},
        "train_number": {"meaning": "Train number", "cat": "Historical", "eta": "Yes", "target": "No"},
        "train_name": {"meaning": "Train name", "cat": "Historical", "eta": "No", "target": "No"},
        "current_station": {"meaning": "Current station code", "cat": "Historical", "eta": "Yes", "target": "No"},
        "current_station_name": {"meaning": "Current station name", "cat": "Historical", "eta": "No", "target": "No"},
        "next_station": {"meaning": "Next station code", "cat": "Scheduled", "eta": "Yes", "target": "No"},
        "next_station_name": {"meaning": "Next station name", "cat": "Scheduled", "eta": "No", "target": "No"},
        "station_sequence": {"meaning": "Stop sequence on route", "cat": "Scheduled", "eta": "Yes", "target": "No"},
        "current_delay_minutes": {"meaning": "Delay at current station (minutes)", "cat": "Operational", "eta": "Yes", "target": "No"},
        "current_speed_kmph": {"meaning": "Current speed (km/h)", "cat": "Simulated", "eta": "Yes", "target": "No"},
        "distance_to_next_station_km": {"meaning": "Distance to next station (km)", "cat": "Scheduled", "eta": "Yes", "target": "No"},
        "historical_section_delay_minutes": {"meaning": "Historical average delay on section", "cat": "Historical", "eta": "Yes", "target": "No"},
        "historical_average_speed_kmph": {"meaning": "Historical average speed on section", "cat": "Historical", "eta": "Yes", "target": "No"},
        "station_dwell_minutes": {"meaning": "Expected dwell time at station", "cat": "Operational", "eta": "Yes", "target": "No"},
        "congestion_level": {"meaning": "Congestion category (Low/Medium/High)", "cat": "Simulated", "eta": "Yes", "target": "No"},
        "weather_condition": {"meaning": "Weather category", "cat": "Simulated", "eta": "Yes", "target": "No"},
        "speed_restriction": {"meaning": "Speed restriction active (0/1)", "cat": "Simulated", "eta": "Yes", "target": "No"},
        "unscheduled_stop": {"meaning": "Unscheduled stop occurred (0/1)", "cat": "Simulated", "eta": "Yes", "target": "No"},
        "preceding_train_delay_minutes": {"meaning": "Delay inherited from preceding movement", "cat": "Operational", "eta": "Yes", "target": "No"},
        "remaining_scheduled_minutes": {"meaning": "Scheduled running time remaining to destination", "cat": "Scheduled", "eta": "Yes", "target": "No"},
        "future_delay_minutes": {"meaning": "Delay at upcoming station / end of section (target)", "cat": "Simulated", "eta": "Yes", "target": "Yes"},
        "predicted_eta_minutes_from_now": {"meaning": "Predicted ETA from current time (outcome field)", "cat": "Simulated", "eta": "Yes", "target": "Yes (alternate)"},
        # ir_train columns
        "journey_id": {"meaning": "Unique journey record ID", "cat": "Historical", "eta": "Yes", "target": "No"},
        "train_type": {"meaning": "Train category", "cat": "Historical", "eta": "Yes", "target": "No"},
        "railway_zone": {"meaning": "Operating zone", "cat": "Historical", "eta": "Yes", "target": "No"},
        "journey_month": {"meaning": "Month of journey", "cat": "Historical", "eta": "Yes", "target": "No"},
        "day_of_week": {"meaning": "Day of week", "cat": "Historical", "eta": "Yes", "target": "No"},
        "departure_hour": {"meaning": "Scheduled departure hour", "cat": "Scheduled", "eta": "Yes", "target": "No"},
        "route_distance_km": {"meaning": "Total route distance", "cat": "Scheduled", "eta": "Yes", "target": "No"},
        "scheduled_journey_minutes": {"meaning": "Total scheduled journey duration", "cat": "Scheduled", "eta": "Yes", "target": "No"},
        "historical_average_delay_minutes": {"meaning": "Historical average delay on route", "cat": "Historical", "eta": "Yes", "target": "No"},
        "average_speed_kmph": {"meaning": "Average running speed", "cat": "Operational", "eta": "Yes", "target": "No"},
        "delay_over_15_minutes": {"meaning": "Binary delay classification target", "cat": "Simulated", "eta": "Yes", "target": "Yes (alternate)"},
        # realtime
        "timestamp": {"meaning": "Event timestamp", "cat": "Simulated", "eta": "Yes", "target": "No"},
        "train_id": {"meaning": "Train identifier", "cat": "Simulated", "eta": "Yes", "target": "No"},
        "latitude": {"meaning": "GPS latitude", "cat": "Simulated", "eta": "Optional", "target": "No"},
        "longitude": {"meaning": "GPS longitude", "cat": "Simulated", "eta": "Optional", "target": "No"},
        "speed": {"meaning": "Current speed", "cat": "Simulated", "eta": "Yes", "target": "No"},
        "delay_minutes": {"meaning": "Current delay", "cat": "Simulated", "eta": "Yes", "target": "No"},
        "event_type": {"meaning": "Operational event type", "cat": "Simulated", "eta": "Yes", "target": "No"},
        # schedules json
        "station_code": {"meaning": "Station code", "cat": "Scheduled", "eta": "Yes", "target": "No"},
        "station_name": {"meaning": "Station name", "cat": "Scheduled", "eta": "No", "target": "No"},
        "arrival": {"meaning": "Scheduled arrival time (HH:MM)", "cat": "Scheduled", "eta": "Yes", "target": "No"},
        "departure": {"meaning": "Scheduled departure time (HH:MM)", "cat": "Scheduled", "eta": "Yes", "target": "No"},
        "day": {"meaning": "Day number on multi-day route", "cat": "Scheduled", "eta": "Yes", "target": "No"},
        "distance_from_source_km": {"meaning": "Distance from origin", "cat": "Scheduled", "eta": "Yes", "target": "No"},
        "source": {"meaning": "Origin station code", "cat": "Scheduled", "eta": "Yes", "target": "No"},
        "destination": {"meaning": "Destination station code", "cat": "Scheduled", "eta": "Yes", "target": "No"},
        # metadata dict columns
        "column": {"meaning": "Field name in ir_train/ir_test", "cat": "Metadata", "eta": "N/A", "target": "No"},
        "description": {"meaning": "Field description", "cat": "Metadata", "eta": "N/A", "target": "No"},
        "data_type": {"meaning": "Declared data type", "cat": "Metadata", "eta": "N/A", "target": "No"},
        "category": {"meaning": "Field category", "cat": "Metadata", "eta": "N/A", "target": "No"},
        "useful_for_eta": {"meaning": "Whether field supports ETA", "cat": "Metadata", "eta": "N/A", "target": "No"},
    }

    lines = [
        "# Data Dictionary — SIH26028 Train ETA System",
        "",
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        "",
        f"> **{SYNTHETIC_DISCLAIMER}**",
        "",
        "## Primary ML dataset: `eta_training_synthetic.csv`",
        "",
        "### Model-ready feature set (Phase 3 input)",
        "",
        "**Features:**",
        "",
    ]
    for f in FEATURE_COLUMNS:
        lines.append(f"- `{f}`")
    lines.extend(
        [
            "",
            f"**Target:** `{PRIMARY_TARGET}`",
            "",
            "### Excluded columns (leakage / identifiers)",
            "",
            "| Column | Reason |",
            "|--------|--------|",
        ]
    )
    for col, reason in LEAKAGE_REPORT.exclusion_reasons.items():
        lines.append(f"| `{col}` | {reason} |")

    lines.extend(
        [
            "",
            "## Full field reference",
            "",
            "| Column | Meaning | Data type | Source file | Category | Useful for ETA? | Potential target? | Notes |",
            "|--------|---------|-----------|-------------|----------|-----------------|-----------------|-------|",
        ]
    )

    for ds in profile.datasets:
        for cp in ds.column_profiles:
            meta = field_meta.get(cp.name, {})
            meaning = meta.get("meaning", "—")
            cat = meta.get("cat", ds.data_class.capitalize())
            eta = meta.get("eta", "—")
            target = meta.get("target", "No")
            notes = ""
            if cp.name == "predicted_eta_minutes_from_now":
                notes = "Exclude from features — leakage"
            elif cp.name in FEATURE_COLUMNS:
                notes = "Included in eta_training_ready.csv"
            elif cp.name == PRIMARY_TARGET:
                notes = "Primary ML target"
            lines.append(
                f"| `{cp.name}` | {meaning} | {cp.dtype} | `{ds.name}` | {cat} | {eta} | {target} | {notes} |"
            )

    lines.append("")
    return "\n".join(lines)


def generate_data_gap_report_md() -> str:
    return "\n".join(
        [
            "# Data Gap Report — SIH26028 Train ETA System",
            "",
            f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
            "",
            f"> **{SYNTHETIC_DISCLAIMER}**",
            "",
            "## AVAILABLE",
            "",
            "Information present in the synthetic data package:",
            "",
            "- **Train information** — `trains.json` (10 trains: number, name, type, source, destination)",
            "- **Station information** — `stations.json` (20 stations: code, name, lat/lon, zone)",
            "- **Route / timetable structure** — `schedules.json` (80 schedule rows: sequence, arrival/departure times, distance)",
            "- **Journey-level historical features** — `ir_train.csv` (20,000 records with delay targets)",
            "- **Station-level ETA training records** — `eta_training_synthetic.csv` (30,000 records)",
            "- **Historical delay features** — `historical_section_delay_minutes`, `historical_average_delay_minutes`, `preceding_train_delay_minutes`",
            "- **Current operational state (simulated)** — speed, congestion, weather, speed restrictions, unscheduled stops",
            "- **Current delay** — `current_delay_minutes` at known station",
            "- **Schedule context** — `remaining_scheduled_minutes`, `station_sequence`, `distance_to_next_station_km`",
            "- **Real-time event sample** — `realtime_simulation_sample.csv` (1,000 timestamped events)",
            "",
            "## DERIVED",
            "",
            "Can be computed from existing synthetic data:",
            "",
            "- **`current_delay_minutes`** — from actual vs scheduled arrival when both exist (already provided in eta dataset)",
            "- **`historical_section_delay`** — aggregate from historical records by train + section",
            "- **`historical_running_time`** — from schedules.json arrival/departure deltas",
            "- **`station_dwell_time`** — departure minus arrival from schedules",
            "- **Route distance remaining** — from `distance_from_source_km` in schedules",
            "- **Delay trend** — delta of delay over consecutive station records per train journey",
            "- **Recovery probability** — model output (Phase 6), not in raw data",
            "",
            "## SIMULATED",
            "",
            "Represented by synthetic/simulator data in this package:",
            "",
            "- **Live GPS position** — `latitude`, `longitude` in realtime sample",
            "- **Live speed** — `current_speed_kmph`, `speed` in event stream",
            "- **Live congestion** — `congestion_level` (Low/Medium/High categories)",
            "- **Weather conditions** — categorical `weather_condition`",
            "- **Speed restrictions and unscheduled stops** — binary flags",
            "- **Real-time operational events** — `event_type` in realtime sample (normal, congestion, speed_restriction, unscheduled_stop, movement)",
            "- **Future delay / ETA outcomes** — `future_delay_minutes`, `predicted_eta_minutes_from_now` (synthetic labels for training)",
            "",
            "## MISSING",
            "",
            "Not present — would ideally come from authorized railway systems:",
            "",
            "- **Authorized Indian Railways live operational feed** (FOIS/RTIS-style real-time tracking)",
            "- **Actual signal aspects** (green/yellow/red) and interlocking state",
            "- **Actual temporary speed restrictions (TSR)** with location and duration from control office",
            "- **Actual maintenance blocks** and possession windows",
            "- **Loco/rake composition** and traction type affecting performance",
            "- **Platform allocation** and crowd-induced dwell extension",
            "- **Official historical running data** validated against Indian Railways records",
            "- **Multi-month station-level actual arrival/departure logs** for robust ML training at national scale",
            "",
            "## Impact on SIH26028 prototype",
            "",
            "The synthetic package is **sufficient to build and demo** the Phase 3 baseline ETA model "
            "and Phase 6 dynamic prediction loop using the simulator. It is **not sufficient** to claim "
            "production accuracy on real Indian Railways operations without replacing synthetic sources "
            "with validated operational data.",
            "",
        ]
    )


def write_all_docs(
    profile: PackageProfile,
    quality: QualityReport,
    profile_path: Path,
    dictionary_path: Path,
    gap_path: Path,
) -> None:
    profile_path.parent.mkdir(parents=True, exist_ok=True)
    profile_path.write_text(generate_data_profile_md(profile, quality), encoding="utf-8")
    dictionary_path.write_text(generate_data_dictionary_md(profile), encoding="utf-8")
    gap_path.write_text(generate_data_gap_report_md(), encoding="utf-8")
