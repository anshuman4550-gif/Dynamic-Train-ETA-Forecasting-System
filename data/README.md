# Data Requirements — SIH26028 ETA Prediction System

This document defines what data the system expects, how to place it, and how unavailable fields are handled.

## Directory layout

```
data/
├── raw/          # Original, unmodified datasets (not committed to git)
├── processed/    # Cleaned and feature-engineered outputs (not committed)
└── sample/       # Small, clearly labeled demo subsets (optional, may be committed)
```

Place your team's datasets in `data/raw/`. Do **not** commit large raw files to git.

## Required data categories

### 1. Historical train running records (primary)

Records of train movements at stations with scheduled vs actual times.

| Internal field | Description | Required |
|----------------|-------------|----------|
| `train_id` | Unique train identifier (e.g. number/code) | Yes |
| `train_name` | Human-readable train name | Recommended |
| `station_id` | Station identifier or code | Yes |
| `station_name` | Station name | Recommended |
| `station_sequence` | Order of station on route (1, 2, 3, …) | Yes |
| `scheduled_arrival` | Timetable arrival time | Yes |
| `scheduled_departure` | Timetable departure time | Yes |
| `actual_arrival` | Observed arrival time | Yes |
| `actual_departure` | Observed departure time | Recommended |
| `timestamp` | Record timestamp | Recommended |

**Used for:** delay calculation, historical delay patterns, ML training, baseline ETA.

### 2. Timetable / route data

| Internal field | Description | Required |
|----------------|-------------|----------|
| `train_id` | Train identifier | Yes |
| `station_id` | Station identifier | Yes |
| `station_sequence` | Stop order | Yes |
| `scheduled_arrival` | Planned arrival | Yes |
| `scheduled_departure` | Planned departure | Yes |
| `distance_to_next_station` | Inter-station distance (km) | Optional |
| `latitude` | Station latitude | Optional |
| `longitude` | Station longitude | Optional |

**Used for:** route reconstruction, remaining travel time, map display.

### 3. Real-time / operational fields (often unavailable in historical data)

| Internal field | Description | Source |
|----------------|-------------|--------|
| `speed` | Current train speed | Real-time feed or **simulator** |
| `current_delay` | Delay at current position | Derived or **simulator** |
| `congestion_level` | Section congestion (0–1 or categorical) | Operational feed or **simulator** |
| `weather_condition` | Weather category or severity | External API or **simulator** |
| `historical_section_delay` | Avg delay on current section | **Derived** from historical data |
| `historical_running_time` | Avg running time for section | **Derived** from historical data |
| `station_dwell_time` | Time spent at station | **Derived** from historical data |

Fields marked **simulator** are provided by the real-time simulator in Phase 7 when no live feed exists. They are never presented as real railway telemetry.

## Schema mapping process

When you add a dataset:

1. **Inspect** — run the data inspection script (Phase 2) to list columns, dtypes, and sample rows.
2. **Map** — document how each source column maps to the internal schema.
3. **Document gaps** — list fields that are missing and how they will be handled (derive, simulate, or omit).
4. **Validate** — check for nulls, duplicate keys, and time format consistency.

A mapping file will be added in Phase 2 at `data/processed/schema_mapping.json`.

## Expected file formats

- **CSV** — preferred for tabular running records
- **JSON** — acceptable for timetable or API exports
- **Parquet** — acceptable for large processed outputs

Use UTF-8 encoding. Datetime columns should be ISO 8601 or clearly documented.

## Data quality checks (Phase 2)

- Unique key: `(train_id, station_id, date)` or equivalent
- `station_sequence` monotonic within a train run
- `actual_arrival` ≥ `scheduled_arrival` is common but not enforced (early arrivals exist)
- No duplicate rows for the same train-station-date

## What we do NOT do

- **Do not fabricate historical running data** and present it as real Indian Railways data.
- **Do not invent model accuracy** on data that has not been evaluated.
- **Do not assume** all fields exist — inspect first, then map.

## Suggested public datasets (team to verify and obtain)

Teams typically source data from:

- Indian Railways open data portals
- RTIS / FOIS-style exports (if available to your institution)
- Competition-provided SIH datasets
- Academic railway delay datasets (with proper attribution)

Document the exact source, license, and date range in this file once data is acquired.

## Next steps

1. Obtain historical train running data and place it in `data/raw/`.
2. Proceed to **Phase 2** — data inspection and preprocessing scripts will map your columns to the internal schema.
