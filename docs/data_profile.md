# Data Profile — SIH26028 Train ETA System

Generated: 2026-09-01 09:36 UTC

> **Disclaimer:** All datasets described here are **SYNTHETIC / SIMULATED** prototype data. They are **NOT** official Indian Railways operational data.

## Package overview

- **Datasets profiled:** 8
- **Quality issues flagged:** 2 (0 errors, 1 warnings, 1 info)
- **Raw data modified:** False

## Dataset relationships

- trains.json (10 trains) → metadata joined on train_number
- stations.json (20 stations) → metadata joined on station_code
- schedules.json (80 rows) → timetable: train_number + station_code + station_sequence + arrival/departure times
- ir_train.csv → journey-level historical features + future_delay_minutes target (20,000 journeys)
- ir_test.csv → same features as ir_train without target columns (2,000 journeys)
- eta_training_synthetic.csv → station-level ETA records linking current_station → next_station with delay/ETA targets (30,000 rows)
- realtime_simulation_sample.csv → timestamped events for trains 12301–12801 with GPS, speed, delay, event_type
- Relationship chain: trains.json + stations.json + schedules.json define route structure; eta_training_synthetic.csv simulates en-route state at each station hop; realtime_simulation_sample.csv simulates live updates

## Dataset summaries

### `ir_train.csv`

- **Purpose:** Synthetic journey-level historical delay records for route-level ML experiments
- **Class:** historical
- **Path:** `/workspace/data/raw/ir_train.csv`
- **Records:** 20,000
- **Columns:** 19
- **Duplicates:** 0 (0.0%)

**Highlights:**
- Unique train_number: 15
- Unique station_dwell_minutes: 107

| Column | Type | Missing % | Unique | Min | Max | Mean |
|--------|------|-----------|--------|-----|-----|------|
| `journey_id` | object | 0.0% | 20000 | — | — | — |
| `train_number` | int64 | 0.0% | 15 | 12301.0 | 13201.0 | 12614.18 |
| `train_type` | object | 0.0% | 5 | — | — | — |
| `railway_zone` | object | 0.0% | 16 | — | — | — |
| `journey_month` | int64 | 0.0% | 12 | 1.0 | 12.0 | 6.45 |
| `day_of_week` | object | 0.0% | 7 | — | — | — |
| `departure_hour` | int64 | 0.0% | 24 | 0.0 | 23.0 | 11.49 |
| `route_distance_km` | int64 | 0.0% | 1760 | 40.0 | 1800.0 | 920.23 |
| `scheduled_journey_minutes` | float64 | 0.0% | 11853 | 45.0 | 3166.1 | 890.01 |
| `historical_average_delay_minutes` | float64 | 0.0% | 369 | 0.1 | 52.0 | 8.06 |
| `preceding_train_delay_minutes` | float64 | 0.0% | 306 | 0.0 | 37.1 | 6.39 |
| `average_speed_kmph` | float64 | 0.0% | 764 | 35.0 | 125.0 | 72.15 |
| `station_dwell_minutes` | float64 | 0.0% | 107 | 1.0 | 12.2 | 4.53 |
| `congestion_level` | object | 0.0% | 3 | — | — | — |
| `weather_condition` | object | 0.0% | 5 | — | — | — |
| `speed_restriction` | int64 | 0.0% | 2 | 0.0 | 1.0 | 0.25 |
| `unscheduled_stop` | int64 | 0.0% | 2 | 0.0 | 1.0 | 0.25 |
| `future_delay_minutes` | float64 | 0.0% | 498 | 0.0 | 53.3 | 19.31 |
| `delay_over_15_minutes` | int64 | 0.0% | 2 | 0.0 | 1.0 | 0.66 |

### `ir_test.csv`

- **Purpose:** Synthetic feature-only test records (no target columns)
- **Class:** historical
- **Path:** `/workspace/data/raw/ir_test.csv`
- **Records:** 2,000
- **Columns:** 17
- **Duplicates:** 0 (0.0%)

**Highlights:**
- Unique train_number: 15
- Unique station_dwell_minutes: 92

| Column | Type | Missing % | Unique | Min | Max | Mean |
|--------|------|-----------|--------|-----|-----|------|
| `journey_id` | object | 0.0% | 2000 | — | — | — |
| `train_number` | int64 | 0.0% | 15 | 12301.0 | 13201.0 | 12634.52 |
| `train_type` | object | 0.0% | 5 | — | — | — |
| `railway_zone` | object | 0.0% | 16 | — | — | — |
| `journey_month` | int64 | 0.0% | 12 | 1.0 | 12.0 | 6.49 |
| `day_of_week` | object | 0.0% | 7 | — | — | — |
| `departure_hour` | int64 | 0.0% | 24 | 0.0 | 23.0 | 11.46 |
| `route_distance_km` | int64 | 0.0% | 1189 | 42.0 | 1800.0 | 913.40 |
| `scheduled_journey_minutes` | float64 | 0.0% | 1875 | 56.8 | 2732.7 | 876.83 |
| `historical_average_delay_minutes` | float64 | 0.0% | 247 | 0.1 | 44.3 | 7.82 |
| `preceding_train_delay_minutes` | float64 | 0.0% | 216 | 0.0 | 33.5 | 6.42 |
| `average_speed_kmph` | float64 | 0.0% | 545 | 35.0 | 115.6 | 72.52 |
| `station_dwell_minutes` | float64 | 0.0% | 92 | 1.0 | 10.9 | 4.52 |
| `congestion_level` | object | 0.0% | 3 | — | — | — |
| `weather_condition` | object | 0.0% | 5 | — | — | — |
| `speed_restriction` | int64 | 0.0% | 2 | 0.0 | 1.0 | 0.25 |
| `unscheduled_stop` | int64 | 0.0% | 2 | 0.0 | 1.0 | 0.26 |

### `ir_data_dictionary.csv`

- **Purpose:** Schema and field descriptions for ir_train/ir_test columns
- **Class:** metadata
- **Path:** `/workspace/data/raw/ir_data_dictionary.csv`
- **Records:** 19
- **Columns:** 5
- **Duplicates:** 0 (0.0%)

| Column | Type | Missing % | Unique | Min | Max | Mean |
|--------|------|-----------|--------|-----|-----|------|
| `column` | object | 0.0% | 19 | — | — | — |
| `description` | object | 0.0% | 19 | — | — | — |
| `data_type` | object | 0.0% | 3 | — | — | — |
| `category` | object | 0.0% | 8 | — | — | — |
| `useful_for_eta` | object | 0.0% | 1 | — | — | — |

### `trains.json`

- **Purpose:** Train metadata (number, name, type, source, destination)
- **Class:** metadata
- **Path:** `/workspace/data/raw/trains.json`
- **Records:** 10
- **Columns:** 5
- **Duplicates:** 0 (0.0%)

**Highlights:**
- Unique train_number: 10

| Column | Type | Missing % | Unique | Min | Max | Mean |
|--------|------|-----------|--------|-----|-----|------|
| `train_number` | int64 | 0.0% | 10 | 12301.0 | 12801.0 | 12462.10 |
| `train_name` | object | 0.0% | 10 | — | — | — |
| `train_type` | object | 0.0% | 5 | — | — | — |
| `source` | object | 0.0% | 7 | — | — | — |
| `destination` | object | 0.0% | 8 | — | — | — |

### `stations.json`

- **Purpose:** Station metadata (code, name, coordinates, zone)
- **Class:** metadata
- **Path:** `/workspace/data/raw/stations.json`
- **Records:** 20
- **Columns:** 5
- **Duplicates:** 0 (0.0%)

**Highlights:**
- Unique station_code: 20
- Unique station_name: 20

| Column | Type | Missing % | Unique | Min | Max | Mean |
|--------|------|-----------|--------|-----|-----|------|
| `station_code` | object | 0.0% | 20 | — | — | — |
| `station_name` | object | 0.0% | 20 | — | — | — |
| `latitude` | float64 | 0.0% | 20 | 13.0827 | 28.6139 | 23.34 |
| `longitude` | float64 | 0.0% | 20 | 75.8648 | 88.2636 | 81.95 |
| `railway_zone` | object | 0.0% | 10 | — | — | — |

### `schedules.json`

- **Purpose:** Timetable: train → station → sequence → scheduled arrival/departure
- **Class:** schedule
- **Path:** `/workspace/data/raw/schedules.json`
- **Records:** 80
- **Columns:** 12
- **Duplicates:** 0 (0.0%)

**Highlights:**
- Unique train_number: 10
- Unique station_code: 20
- Unique station_name: 20

| Column | Type | Missing % | Unique | Min | Max | Mean |
|--------|------|-----------|--------|-----|-----|------|
| `train_number` | int64 | 0.0% | 10 | 12301.0 | 12801.0 | 12462.10 |
| `train_name` | object | 0.0% | 10 | — | — | — |
| `station_code` | object | 0.0% | 20 | — | — | — |
| `station_name` | object | 0.0% | 20 | — | — | — |
| `station_sequence` | int64 | 0.0% | 8 | 1.0 | 8.0 | 4.50 |
| `arrival` | object | 0.0% | 77 | — | — | — |
| `departure` | object | 0.0% | 77 | — | — | — |
| `day` | int64 | 0.0% | 1 | 1.0 | 1.0 | 1.00 |
| `distance_from_source_km` | float64 | 0.0% | 71 | 0.0 | 875.2 | 381.78 |
| `latitude` | float64 | 0.0% | 20 | 13.0827 | 28.6139 | 24.41 |
| `longitude` | float64 | 0.0% | 20 | 75.8648 | 88.2636 | 81.12 |
| `railway_zone` | object | 0.0% | 10 | — | — | — |

### `eta_training_synthetic.csv`

- **Purpose:** Primary station-level ETA ML training dataset (synthetic)
- **Class:** simulated
- **Path:** `/workspace/data/processed/eta_training_synthetic.csv`
- **Records:** 30,000
- **Columns:** 22
- **Duplicates:** 0 (0.0%)

**Highlights:**
- Unique train_number: 10
- Unique current_station: 19
- Unique current_station_name: 19

| Column | Type | Missing % | Unique | Min | Max | Mean |
|--------|------|-----------|--------|-----|-----|------|
| `record_id` | object | 0.0% | 30000 | — | — | — |
| `train_number` | int64 | 0.0% | 10 | 12301.0 | 12801.0 | 12462.22 |
| `train_name` | object | 0.0% | 10 | — | — | — |
| `current_station` | object | 0.0% | 19 | — | — | — |
| `current_station_name` | object | 0.0% | 19 | — | — | — |
| `next_station` | object | 0.0% | 19 | — | — | — |
| `next_station_name` | object | 0.0% | 19 | — | — | — |
| `station_sequence` | int64 | 0.0% | 7 | 1.0 | 7.0 | 3.99 |
| `current_delay_minutes` | float64 | 0.0% | 368 | 0.0 | 53.1 | 7.99 |
| `current_speed_kmph` | float64 | 0.0% | 904 | 30.0 | 125.0 | 77.98 |
| `distance_to_next_station_km` | float64 | 0.0% | 1601 | 20.0 | 180.0 | 100.32 |
| `historical_section_delay_minutes` | float64 | 0.0% | 292 | 0.0 | 41.6 | 6.01 |
| `historical_average_speed_kmph` | float64 | 0.0% | 639 | 36.2 | 114.0 | 75.93 |
| `station_dwell_minutes` | float64 | 0.0% | 104 | 1.0 | 12.0 | 4.05 |
| `congestion_level` | object | 0.0% | 3 | — | — | — |
| `weather_condition` | object | 0.0% | 5 | — | — | — |
| `speed_restriction` | int64 | 0.0% | 2 | 0.0 | 1.0 | 0.25 |
| `unscheduled_stop` | int64 | 0.0% | 2 | 0.0 | 1.0 | 0.25 |
| `preceding_train_delay_minutes` | float64 | 0.0% | 262 | 0.0 | 36.3 | 4.50 |
| `remaining_scheduled_minutes` | float64 | 0.0% | 2004 | 9.8 | 326.0 | 80.42 |
| `future_delay_minutes` | float64 | 0.0% | 513 | 0.0 | 67.2 | 19.74 |
| `predicted_eta_minutes_from_now` | float64 | 0.0% | 2135 | 18.1 | 354.9 | 104.21 |

### `realtime_simulation_sample.csv`

- **Purpose:** Sample real-time event stream for dynamic ETA demo (synthetic)
- **Class:** simulated
- **Path:** `/workspace/data/processed/realtime_simulation_sample.csv`
- **Records:** 1,000
- **Columns:** 11
- **Duplicates:** 0 (0.0%)

**Highlights:**
- Unique train_id: 10
- Unique current_station: 19
- Unique next_station: 19

| Column | Type | Missing % | Unique | Min | Max | Mean |
|--------|------|-----------|--------|-----|-----|------|
| `timestamp` | object | 0.0% | 1000 | — | — | — |
| `train_id` | int64 | 0.0% | 10 | 12301.0 | 12801.0 | 12455.92 |
| `latitude` | float64 | 0.0% | 19 | 13.0827 | 28.6139 | 24.55 |
| `longitude` | float64 | 0.0% | 19 | 75.8648 | 88.2636 | 81.53 |
| `speed` | float64 | 0.0% | 529 | 18.2 | 125.0 | 74.54 |
| `current_station` | object | 0.0% | 19 | — | — | — |
| `next_station` | object | 0.0% | 19 | — | — | — |
| `delay_minutes` | float64 | 0.0% | 287 | 0.0 | 35.9 | 12.22 |
| `event_type` | object | 0.0% | 5 | — | — | — |
| `congestion_level` | object | 0.0% | 3 | — | — | — |
| `weather_condition` | object | 0.0% | 5 | — | — | — |

## Data quality findings

| Severity | Dataset | Check | Count | Message | Action |
|----------|---------|-------|-------|---------|--------|
| warning | `ir_train.csv` | invalid_train_id | 6740 | Train numbers not in trains.json: [12345, 12901, 13001, 13101, 13201] | Flagged only — raw records retained (not modified). |
| info | `eta_training_synthetic.csv` | target_leakage_risk | 0 | predicted_eta_minutes_from_now ≈ remaining_scheduled_minutes + future_delay_minutes (MAE=4.05 min). Must be excluded from features. | Documented in feature_manifest.json and leakage.py. |

## Limitations

- Data is synthetic — patterns may not reflect real Indian Railways operations.
- `ir_train.csv` is **journey-level**, not station-level; use `eta_training_synthetic.csv` for station ETA.
- 5 train numbers in `ir_train.csv` are absent from `trains.json` metadata (6740 rows flagged).
- No authorized live operational feed — real-time fields are simulated.
- `predicted_eta_minutes_from_now` is derived from schedule + future delay — excluded from ML features.
