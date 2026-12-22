# Data Dictionary — SIH26028 Train ETA System

Generated: 2026-09-01 09:36 UTC

> **SYNTHETIC / SIMULATED prototype data — NOT official Indian Railways operational data.**

## Primary ML dataset: `eta_training_synthetic.csv`

### Model-ready feature set (Phase 3 input)

**Features:**

- `train_number`
- `current_station`
- `next_station`
- `station_sequence`
- `current_delay_minutes`
- `current_speed_kmph`
- `distance_to_next_station_km`
- `historical_section_delay_minutes`
- `historical_average_speed_kmph`
- `station_dwell_minutes`
- `congestion_level`
- `weather_condition`
- `speed_restriction`
- `unscheduled_stop`
- `preceding_train_delay_minutes`
- `remaining_scheduled_minutes`

**Target:** `future_delay_minutes`

### Excluded columns (leakage / identifiers)

| Column | Reason |
|--------|--------|
| `record_id` | Unique row identifier — no predictive value; causes overfitting. |
| `train_name` | Redundant with train_number; high cardinality text. |
| `current_station_name` | Redundant with current_station code. |
| `next_station_name` | Redundant with next_station code. |
| `future_delay_minutes` | Primary target — delay at next/upcoming station outcome. |
| `predicted_eta_minutes_from_now` | Post-prediction outcome field. Strongly derived from remaining_scheduled_minutes + future_delay_minutes (MAE ≈ 4 min on synthetic data). Using it as input would leak target information. |

## Full field reference

| Column | Meaning | Data type | Source file | Category | Useful for ETA? | Potential target? | Notes |
|--------|---------|-----------|-------------|----------|-----------------|-----------------|-------|
| `journey_id` | Unique journey record ID | object | `ir_train.csv` | Historical | Yes | No |  |
| `train_number` | Train number | int64 | `ir_train.csv` | Historical | Yes | No | Included in eta_training_ready.csv |
| `train_type` | Train category | object | `ir_train.csv` | Historical | Yes | No |  |
| `railway_zone` | Operating zone | object | `ir_train.csv` | Historical | Yes | No |  |
| `journey_month` | Month of journey | int64 | `ir_train.csv` | Historical | Yes | No |  |
| `day_of_week` | Day of week | object | `ir_train.csv` | Historical | Yes | No |  |
| `departure_hour` | Scheduled departure hour | int64 | `ir_train.csv` | Scheduled | Yes | No |  |
| `route_distance_km` | Total route distance | int64 | `ir_train.csv` | Scheduled | Yes | No |  |
| `scheduled_journey_minutes` | Total scheduled journey duration | float64 | `ir_train.csv` | Scheduled | Yes | No |  |
| `historical_average_delay_minutes` | Historical average delay on route | float64 | `ir_train.csv` | Historical | Yes | No |  |
| `preceding_train_delay_minutes` | Delay inherited from preceding movement | float64 | `ir_train.csv` | Operational | Yes | No | Included in eta_training_ready.csv |
| `average_speed_kmph` | Average running speed | float64 | `ir_train.csv` | Operational | Yes | No |  |
| `station_dwell_minutes` | Expected dwell time at station | float64 | `ir_train.csv` | Operational | Yes | No | Included in eta_training_ready.csv |
| `congestion_level` | Congestion category (Low/Medium/High) | object | `ir_train.csv` | Simulated | Yes | No | Included in eta_training_ready.csv |
| `weather_condition` | Weather category | object | `ir_train.csv` | Simulated | Yes | No | Included in eta_training_ready.csv |
| `speed_restriction` | Speed restriction active (0/1) | int64 | `ir_train.csv` | Simulated | Yes | No | Included in eta_training_ready.csv |
| `unscheduled_stop` | Unscheduled stop occurred (0/1) | int64 | `ir_train.csv` | Simulated | Yes | No | Included in eta_training_ready.csv |
| `future_delay_minutes` | Delay at upcoming station / end of section (target) | float64 | `ir_train.csv` | Simulated | Yes | Yes | Primary ML target |
| `delay_over_15_minutes` | Binary delay classification target | int64 | `ir_train.csv` | Simulated | Yes | Yes (alternate) |  |
| `journey_id` | Unique journey record ID | object | `ir_test.csv` | Historical | Yes | No |  |
| `train_number` | Train number | int64 | `ir_test.csv` | Historical | Yes | No | Included in eta_training_ready.csv |
| `train_type` | Train category | object | `ir_test.csv` | Historical | Yes | No |  |
| `railway_zone` | Operating zone | object | `ir_test.csv` | Historical | Yes | No |  |
| `journey_month` | Month of journey | int64 | `ir_test.csv` | Historical | Yes | No |  |
| `day_of_week` | Day of week | object | `ir_test.csv` | Historical | Yes | No |  |
| `departure_hour` | Scheduled departure hour | int64 | `ir_test.csv` | Scheduled | Yes | No |  |
| `route_distance_km` | Total route distance | int64 | `ir_test.csv` | Scheduled | Yes | No |  |
| `scheduled_journey_minutes` | Total scheduled journey duration | float64 | `ir_test.csv` | Scheduled | Yes | No |  |
| `historical_average_delay_minutes` | Historical average delay on route | float64 | `ir_test.csv` | Historical | Yes | No |  |
| `preceding_train_delay_minutes` | Delay inherited from preceding movement | float64 | `ir_test.csv` | Operational | Yes | No | Included in eta_training_ready.csv |
| `average_speed_kmph` | Average running speed | float64 | `ir_test.csv` | Operational | Yes | No |  |
| `station_dwell_minutes` | Expected dwell time at station | float64 | `ir_test.csv` | Operational | Yes | No | Included in eta_training_ready.csv |
| `congestion_level` | Congestion category (Low/Medium/High) | object | `ir_test.csv` | Simulated | Yes | No | Included in eta_training_ready.csv |
| `weather_condition` | Weather category | object | `ir_test.csv` | Simulated | Yes | No | Included in eta_training_ready.csv |
| `speed_restriction` | Speed restriction active (0/1) | int64 | `ir_test.csv` | Simulated | Yes | No | Included in eta_training_ready.csv |
| `unscheduled_stop` | Unscheduled stop occurred (0/1) | int64 | `ir_test.csv` | Simulated | Yes | No | Included in eta_training_ready.csv |
| `column` | Field name in ir_train/ir_test | object | `ir_data_dictionary.csv` | Metadata | N/A | No |  |
| `description` | Field description | object | `ir_data_dictionary.csv` | Metadata | N/A | No |  |
| `data_type` | Declared data type | object | `ir_data_dictionary.csv` | Metadata | N/A | No |  |
| `category` | Field category | object | `ir_data_dictionary.csv` | Metadata | N/A | No |  |
| `useful_for_eta` | Whether field supports ETA | object | `ir_data_dictionary.csv` | Metadata | N/A | No |  |
| `train_number` | Train number | int64 | `trains.json` | Historical | Yes | No | Included in eta_training_ready.csv |
| `train_name` | Train name | object | `trains.json` | Historical | No | No |  |
| `train_type` | Train category | object | `trains.json` | Historical | Yes | No |  |
| `source` | Origin station code | object | `trains.json` | Scheduled | Yes | No |  |
| `destination` | Destination station code | object | `trains.json` | Scheduled | Yes | No |  |
| `station_code` | Station code | object | `stations.json` | Scheduled | Yes | No |  |
| `station_name` | Station name | object | `stations.json` | Scheduled | No | No |  |
| `latitude` | GPS latitude | float64 | `stations.json` | Simulated | Optional | No |  |
| `longitude` | GPS longitude | float64 | `stations.json` | Simulated | Optional | No |  |
| `railway_zone` | Operating zone | object | `stations.json` | Historical | Yes | No |  |
| `train_number` | Train number | int64 | `schedules.json` | Historical | Yes | No | Included in eta_training_ready.csv |
| `train_name` | Train name | object | `schedules.json` | Historical | No | No |  |
| `station_code` | Station code | object | `schedules.json` | Scheduled | Yes | No |  |
| `station_name` | Station name | object | `schedules.json` | Scheduled | No | No |  |
| `station_sequence` | Stop sequence on route | int64 | `schedules.json` | Scheduled | Yes | No | Included in eta_training_ready.csv |
| `arrival` | Scheduled arrival time (HH:MM) | object | `schedules.json` | Scheduled | Yes | No |  |
| `departure` | Scheduled departure time (HH:MM) | object | `schedules.json` | Scheduled | Yes | No |  |
| `day` | Day number on multi-day route | int64 | `schedules.json` | Scheduled | Yes | No |  |
| `distance_from_source_km` | Distance from origin | float64 | `schedules.json` | Scheduled | Yes | No |  |
| `latitude` | GPS latitude | float64 | `schedules.json` | Simulated | Optional | No |  |
| `longitude` | GPS longitude | float64 | `schedules.json` | Simulated | Optional | No |  |
| `railway_zone` | Operating zone | object | `schedules.json` | Historical | Yes | No |  |
| `record_id` | Unique station-level record identifier | object | `eta_training_synthetic.csv` | Simulated | No | No |  |
| `train_number` | Train number | int64 | `eta_training_synthetic.csv` | Historical | Yes | No | Included in eta_training_ready.csv |
| `train_name` | Train name | object | `eta_training_synthetic.csv` | Historical | No | No |  |
| `current_station` | Current station code | object | `eta_training_synthetic.csv` | Historical | Yes | No | Included in eta_training_ready.csv |
| `current_station_name` | Current station name | object | `eta_training_synthetic.csv` | Historical | No | No |  |
| `next_station` | Next station code | object | `eta_training_synthetic.csv` | Scheduled | Yes | No | Included in eta_training_ready.csv |
| `next_station_name` | Next station name | object | `eta_training_synthetic.csv` | Scheduled | No | No |  |
| `station_sequence` | Stop sequence on route | int64 | `eta_training_synthetic.csv` | Scheduled | Yes | No | Included in eta_training_ready.csv |
| `current_delay_minutes` | Delay at current station (minutes) | float64 | `eta_training_synthetic.csv` | Operational | Yes | No | Included in eta_training_ready.csv |
| `current_speed_kmph` | Current speed (km/h) | float64 | `eta_training_synthetic.csv` | Simulated | Yes | No | Included in eta_training_ready.csv |
| `distance_to_next_station_km` | Distance to next station (km) | float64 | `eta_training_synthetic.csv` | Scheduled | Yes | No | Included in eta_training_ready.csv |
| `historical_section_delay_minutes` | Historical average delay on section | float64 | `eta_training_synthetic.csv` | Historical | Yes | No | Included in eta_training_ready.csv |
| `historical_average_speed_kmph` | Historical average speed on section | float64 | `eta_training_synthetic.csv` | Historical | Yes | No | Included in eta_training_ready.csv |
| `station_dwell_minutes` | Expected dwell time at station | float64 | `eta_training_synthetic.csv` | Operational | Yes | No | Included in eta_training_ready.csv |
| `congestion_level` | Congestion category (Low/Medium/High) | object | `eta_training_synthetic.csv` | Simulated | Yes | No | Included in eta_training_ready.csv |
| `weather_condition` | Weather category | object | `eta_training_synthetic.csv` | Simulated | Yes | No | Included in eta_training_ready.csv |
| `speed_restriction` | Speed restriction active (0/1) | int64 | `eta_training_synthetic.csv` | Simulated | Yes | No | Included in eta_training_ready.csv |
| `unscheduled_stop` | Unscheduled stop occurred (0/1) | int64 | `eta_training_synthetic.csv` | Simulated | Yes | No | Included in eta_training_ready.csv |
| `preceding_train_delay_minutes` | Delay inherited from preceding movement | float64 | `eta_training_synthetic.csv` | Operational | Yes | No | Included in eta_training_ready.csv |
| `remaining_scheduled_minutes` | Scheduled running time remaining to destination | float64 | `eta_training_synthetic.csv` | Scheduled | Yes | No | Included in eta_training_ready.csv |
| `future_delay_minutes` | Delay at upcoming station / end of section (target) | float64 | `eta_training_synthetic.csv` | Simulated | Yes | Yes | Primary ML target |
| `predicted_eta_minutes_from_now` | Predicted ETA from current time (outcome field) | float64 | `eta_training_synthetic.csv` | Simulated | Yes | Yes (alternate) | Exclude from features — leakage |
| `timestamp` | Event timestamp | object | `realtime_simulation_sample.csv` | Simulated | Yes | No |  |
| `train_id` | Train identifier | int64 | `realtime_simulation_sample.csv` | Simulated | Yes | No |  |
| `latitude` | GPS latitude | float64 | `realtime_simulation_sample.csv` | Simulated | Optional | No |  |
| `longitude` | GPS longitude | float64 | `realtime_simulation_sample.csv` | Simulated | Optional | No |  |
| `speed` | Current speed | float64 | `realtime_simulation_sample.csv` | Simulated | Yes | No |  |
| `current_station` | Current station code | object | `realtime_simulation_sample.csv` | Historical | Yes | No | Included in eta_training_ready.csv |
| `next_station` | Next station code | object | `realtime_simulation_sample.csv` | Scheduled | Yes | No | Included in eta_training_ready.csv |
| `delay_minutes` | Current delay | float64 | `realtime_simulation_sample.csv` | Simulated | Yes | No |  |
| `event_type` | Operational event type | object | `realtime_simulation_sample.csv` | Simulated | Yes | No |  |
| `congestion_level` | Congestion category (Low/Medium/High) | object | `realtime_simulation_sample.csv` | Simulated | Yes | No | Included in eta_training_ready.csv |
| `weather_condition` | Weather category | object | `realtime_simulation_sample.csv` | Simulated | Yes | No | Included in eta_training_ready.csv |
