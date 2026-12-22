# Real-time train simulator — SIH26028

> **DEMONSTRATION/SIMULATION only** — not an official Indian Railways live feed.

## Components

| Module | Purpose |
|--------|---------|
| `config.py` | `SimulatorConfig` — train ID, update interval, event probability |
| `event_generator.py` | Simulated operational events (congestion, weather, etc.) |
| `train_simulator.py` | Route-following movement + periodic state updates |

## Data sources (read-only)

- `data/raw/schedules.json` — route, station sequence, coordinates, distances
- Does **not** generate or modify historical training data

## Output fields

Each `TrainStateUpdate` includes:

`timestamp`, `train_id`, `latitude`, `longitude`, `speed`, `current_station`, `next_station`, `current_delay_minutes`, `congestion_level`, `weather_condition`, `event_type`

Plus `data_source: "SIMULATED"`.

## Supported events

- `normal` / `movement` — routine progress
- `congestion`
- `speed_restriction`
- `unscheduled_stop`
- `weather_deterioration`
- `congestion_cleared`

## Usage

```python
from simulator import SimulatorConfig, TrainSimulator

config = SimulatorConfig(
    train_id=12301,
    update_interval_seconds=30.0,
    event_probability=0.15,
    max_updates=20,
)
sim = TrainSimulator(config)

for update in sim.run():
    print(update.to_dict())
```

CLI:

```bash
python -m simulator.train_simulator
```

## Tests

```bash
PYTHONPATH=/workspace pytest backend/tests/test_simulator.py -v
```

## Integration

Feed simulator updates into `ml.services.DynamicEtaEngine` in Phase 8 (FastAPI/WebSocket).
