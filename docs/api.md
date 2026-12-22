# API Reference — SIH26028 Train ETA

> **SYNTHETIC prototype data** — not an official Indian Railways live feed.

Base URL: `/api/v1`

Interactive docs: `/docs` (Swagger) and `/redoc`

## REST endpoints

### `GET /trains`

List trains from `data/raw/trains.json` with route station counts.

### `GET /trains/{train_id}`

Train metadata and full route from `schedules.json`.

**404** if train not found.

### `GET /trains/{train_id}/forecast`

Dynamic ETA forecast using XGBoost (`DynamicEtaEngine`).

Uses latest in-memory state (WebSocket/simulator) or route defaults.

Response includes `contributing_factors` (model inputs, not causal claims).

**503** if ML model unavailable.

### `GET /trains/{train_id}/risk`

Delay/congestion risk scores derived from forecast + operational state.

## WebSocket — `WS /realtime`

### Client → server

```json
{"action": "subscribe", "train_id": 12301}
{"action": "start_simulation", "train_id": 12301, "update_interval_seconds": 5}
{"action": "state_update", "state": { "...": "..." }}
{"action": "stop_simulation"}
```

### Server → client

```json
{
  "type": "eta_prediction",
  "train_id": 12301,
  "state": { "..." },
  "forecast": {
    "predicted_eta_minutes_from_now": 142.5,
    "predicted_delay_minutes": 22.5,
    "delay_trend": "increasing",
    "model_version": "xgboost_eta_v1"
  },
  "data_source": "SIMULATED realtime — not official Indian Railways live feed"
}
```

## Health

`GET /health` — model loaded, database connectivity, version.

## Architecture

```
routes → services → ml/predictor (DynamicEtaEngine)
                  → metadata_service (JSON files)
                  → state_store (in-memory)
WebSocket → simulator → forecast_service
```

ML logic is **not** in route handlers.
