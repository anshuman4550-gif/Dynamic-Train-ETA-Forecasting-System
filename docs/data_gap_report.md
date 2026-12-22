# Data Gap Report — SIH26028 Train ETA System

Generated: 2026-09-01 09:36 UTC

> **SYNTHETIC / SIMULATED prototype data — NOT official Indian Railways operational data.**

## AVAILABLE

Information present in the synthetic data package:

- **Train information** — `trains.json` (10 trains: number, name, type, source, destination)
- **Station information** — `stations.json` (20 stations: code, name, lat/lon, zone)
- **Route / timetable structure** — `schedules.json` (80 schedule rows: sequence, arrival/departure times, distance)
- **Journey-level historical features** — `ir_train.csv` (20,000 records with delay targets)
- **Station-level ETA training records** — `eta_training_synthetic.csv` (30,000 records)
- **Historical delay features** — `historical_section_delay_minutes`, `historical_average_delay_minutes`, `preceding_train_delay_minutes`
- **Current operational state (simulated)** — speed, congestion, weather, speed restrictions, unscheduled stops
- **Current delay** — `current_delay_minutes` at known station
- **Schedule context** — `remaining_scheduled_minutes`, `station_sequence`, `distance_to_next_station_km`
- **Real-time event sample** — `realtime_simulation_sample.csv` (1,000 timestamped events)

## DERIVED

Can be computed from existing synthetic data:

- **`current_delay_minutes`** — from actual vs scheduled arrival when both exist (already provided in eta dataset)
- **`historical_section_delay`** — aggregate from historical records by train + section
- **`historical_running_time`** — from schedules.json arrival/departure deltas
- **`station_dwell_time`** — departure minus arrival from schedules
- **Route distance remaining** — from `distance_from_source_km` in schedules
- **Delay trend** — delta of delay over consecutive station records per train journey
- **Recovery probability** — model output (Phase 6), not in raw data

## SIMULATED

Represented by synthetic/simulator data in this package:

- **Live GPS position** — `latitude`, `longitude` in realtime sample
- **Live speed** — `current_speed_kmph`, `speed` in event stream
- **Live congestion** — `congestion_level` (Low/Medium/High categories)
- **Weather conditions** — categorical `weather_condition`
- **Speed restrictions and unscheduled stops** — binary flags
- **Real-time operational events** — `event_type` in realtime sample (normal, congestion, speed_restriction, unscheduled_stop, movement)
- **Future delay / ETA outcomes** — `future_delay_minutes`, `predicted_eta_minutes_from_now` (synthetic labels for training)

## MISSING

Not present — would ideally come from authorized railway systems:

- **Authorized Indian Railways live operational feed** (FOIS/RTIS-style real-time tracking)
- **Actual signal aspects** (green/yellow/red) and interlocking state
- **Actual temporary speed restrictions (TSR)** with location and duration from control office
- **Actual maintenance blocks** and possession windows
- **Loco/rake composition** and traction type affecting performance
- **Platform allocation** and crowd-induced dwell extension
- **Official historical running data** validated against Indian Railways records
- **Multi-month station-level actual arrival/departure logs** for robust ML training at national scale

## Impact on SIH26028 prototype

The synthetic package is **sufficient to build and demo** the Phase 3 baseline ETA model and Phase 6 dynamic prediction loop using the simulator. It is **not sufficient** to claim production accuracy on real Indian Railways operations without replacing synthetic sources with validated operational data.
