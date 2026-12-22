# Data cleaning decisions — Phase 2

This document records every cleaning decision applied by `ml/preprocessing/clean.py`.
Raw files in `data/raw/` are **never modified**.

## General principles

1. **No silent column drops** — unmapped raw columns are preserved with a `raw__` prefix.
2. **No random imputation** — missing operational values (speed, congestion, weather) are not filled.
3. **Derived fields only when justified** — `current_delay` is computed from `actual_arrival - scheduled_arrival` when both exist.
4. **Flag, don't delete** — suspicious values are flagged with `_flag_*` columns rather than removed.
5. **Exact duplicate removal only** — full-row duplicates are dropped; partial duplicates are kept for manual review.

## Timestamp handling

| Rule | Rationale |
|------|-----------|
| Parse with `pd.to_datetime(..., errors='coerce')` | Invalid strings become `NaT`, not guessed values |
| Do not timezone-assume unless source specifies | Avoid shifting IST/UTC incorrectly |
| Log count of unparseable values | Transparency for data quality reports |

## Delay handling

| Rule | Rationale |
|------|-----------|
| `current_delay = actual_arrival - scheduled_arrival` (minutes) | Standard railway delay definition |
| Negative delay allowed | Trains can arrive early |
| Flag if delay < -60 minutes | Extreme early arrival may indicate data error |
| Do not cap or clip delays | Preserve distribution for ML training |

## Impossible value detection

| Condition | Action |
|-----------|--------|
| `speed < 0` | Flag `_flag_negative_speed` |
| `station_sequence < 1` | Flag `_flag_bad_sequence` |
| `current_delay < -60` | Flag `_flag_extreme_early` |

Flagged rows are **retained** in cleaned output for audit.

## Duplicate handling

- Remove rows that are identical across all columns.
- Do not deduplicate on `(train_id, station_id, date)` until mapping confirms those columns exist.

## Missing fields

When SIH26028-required fields are absent from raw data:

- They are documented in `docs/data_dictionary.md` and `data/processed/schema_mapping.json`.
- They are **not invented** or filled with defaults.
- Derived fields (`historical_section_delay`, `station_dwell_time`) are created in later phases when sufficient history exists.

## Output

| Artifact | Location |
|----------|----------|
| Inspection report | `data/processed/inspection_report.json` |
| Schema mapping | `data/processed/schema_mapping.json` |
| Cleaned data | `data/processed/train_movements_cleaned.parquet` |
| Data dictionary | `docs/data_dictionary.md` |
