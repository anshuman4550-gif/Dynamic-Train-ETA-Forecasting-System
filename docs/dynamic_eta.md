# Dynamic ETA Engine — SIH26028

> Predictions use **XGBoost trained on SYNTHETIC data** — not official Indian Railways operational data. Operational **events are simulated** unless sourced from a live feed.

## Overview

The Dynamic ETA Engine recalculates station-wise ETA whenever a train's **current state** changes or a **simulated operational event** occurs. It wraps the trained XGBoost model (`xgboost_eta_v1`) in a reusable service layer for Phase 6+ API and simulator integration.

## Architecture

```
ml/services/
├── feature_builder.py   # Validate state, enrich metadata, build model features
├── eta_engine.py        # Events, inference, trend tracking
└── __init__.py
```

## Prediction flow

```mermaid
flowchart LR
    A[TrainState input] --> B[Validate inputs]
    B --> C[Enrich metadata]
    C --> D[Build feature matrix]
    D --> E[XGBoost predict delay]
    E --> F[ETA = remaining_scheduled + predicted_delay]
    F --> G[ForecastResult + delay_trend]
```

### Step-by-step

1. **Input** — Caller provides current train state (delay, speed, congestion, etc.).
2. **Validation** — Reject invalid train IDs, stations, negative speed/delay, unknown categories.
3. **Enrichment** — Join `train_type` from `trains.json`, `railway_zone` from `stations.json`, `station_sequence` from `schedules.json`. Derive `historical_average_speed_kmph` from current speed if not supplied.
4. **Feature encoding** — One-hot encode categoricals; align columns to saved model feature list.
5. **Inference** — XGBoost predicts `future_delay_minutes` (non-negative clip).
6. **ETA calculation** — `predicted_eta_minutes_from_now = remaining_scheduled_minutes + predicted_delay_minutes`.
7. **Trend** — Compare to last forecast for same `train_id`: `initial`, `increasing`, `decreasing`, or `stable` (±0.5 min threshold).

## Input schema

| Field | Type | Description |
|-------|------|-------------|
| `train_id` | int | Train number (must exist in `trains.json`) |
| `current_station` | str | Current station code |
| `next_station` | str | Next station code |
| `current_delay_minutes` | float | Delay at current position |
| `current_speed_kmph` | float | Current speed |
| `distance_to_next_station_km` | float | Distance to next stop |
| `historical_section_delay_minutes` | float | Historical section delay |
| `station_dwell_minutes` | float | Dwell time |
| `congestion_level` | str | `Low` / `Medium` / `High` |
| `weather_condition` | str | `Clear`, `Cloudy`, `Fog`, `Rain`, `Heavy Rain` |
| `speed_restriction` | int | `0` or `1` |
| `unscheduled_stop` | int | `0` or `1` |
| `preceding_train_delay_minutes` | float | Upstream delay |
| `remaining_scheduled_minutes` | float | Scheduled time remaining |

## Output schema

```json
{
  "train_id": 12301,
  "current_station": "PNBE",
  "next_station": "ARA",
  "predicted_eta_minutes_from_now": 142.5,
  "predicted_delay_minutes": 22.5,
  "delay_trend": "increasing",
  "model_version": "xgboost_eta_v1"
}
```

## Operational events (simulated)

Events modify state **before** re-prediction. All event applications are tagged `source: "simulated"`.

| Event | State changes |
|-------|---------------|
| `NORMAL_OPERATION` | No mutation (audit only) |
| `CONGESTION` | `congestion_level → High` |
| `CONGESTION_CLEARED` | `congestion_level → Low` |
| `SPEED_RESTRICTION` | `speed_restriction → 1`, speed reduced (default 70% or payload) |
| `UNSCHEDULED_STOP` | `unscheduled_stop → 1`, speed → 0, delay increased |
| `WEATHER_CHANGE` | `weather_condition` from payload (required) |

### Dynamic update example

```python
from ml.services import DynamicEtaEngine, TrainState, OperationalEvent

engine = DynamicEtaEngine()

state1 = TrainState(train_id=12301, current_station="PNBE", next_station="ARA", ...)
r1 = engine.predict(state1)  # delay=10, speed=80, congestion=Low

state2 = TrainState(..., current_delay_minutes=18, current_speed_kmph=65, congestion_level="High")
r2 = engine.predict(state2)  # updated forecast, delay_trend vs r1

state3 = TrainState(..., current_delay_minutes=14, current_speed_kmph=85, congestion_level="Low")
r3 = engine.predict(state3)  # further update
```

Or via events:

```python
forecast, event = engine.predict_with_event(state, OperationalEvent.CONGESTION)
```

## Leakage prevention

The engine never accepts or uses:

- `future_delay_minutes` (target)
- `predicted_eta_minutes_from_now` from historical records as input
- Any post-prediction outcome fields

## Usage

```python
from ml.services import DynamicEtaEngine, TrainState

engine = DynamicEtaEngine()
result = engine.predict(train_state)
print(result.to_dict())
```

Requires trained model at `ml/models/xgboost_eta_v1.joblib` (run `python -m ml.training.train_xgboost`).

## Limitations

- Metadata lookups (`station_sequence`, `train_type`, `railway_zone`) depend on synthetic JSON files in `data/raw/`.
- Event handlers apply **deterministic simulated mutations** — not real FOIS/RTIS telemetry.
- Trend tracking is in-memory per engine instance; persist externally for production.
- Model feature columns are fixed at training time — new trains/stations require retraining or column mapping updates.

## Tests

```bash
PYTHONPATH=/workspace pytest backend/tests/test_eta_engine.py -v
```

Covers: normal prediction, delay change, congestion, speed restriction, congestion cleared, dynamic trends, invalid input rejection.
