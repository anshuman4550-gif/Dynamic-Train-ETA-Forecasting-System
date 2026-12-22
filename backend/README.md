# Backend — Train ETA Prediction API

FastAPI backend for dynamic ETA forecasting, ML inference, and real-time WebSocket updates.

## Setup

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Ensure the XGBoost model exists:

```bash
cd .. && PYTHONPATH=. python -m ml.training.train_xgboost
```

## Run API

```bash
cd backend
PYTHONPATH=..:../backend uvicorn app.main:app --reload --host 0.0.0.0 --port 43123
```

- Swagger UI: http://127.0.0.1:43123/docs
- Health: http://127.0.0.1:43123/health

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/trains` | List trains (from `trains.json`) |
| GET | `/api/v1/trains/{train_id}` | Train detail + route |
| GET | `/api/v1/trains/{train_id}/forecast` | ML ETA forecast |
| GET | `/api/v1/trains/{train_id}/risk` | Delay/congestion risk |
| WS | `/api/v1/realtime` | Simulated state → ETA updates |

> **Disclaimer:** Uses SYNTHETIC prototype data — not official Indian Railways live feed.

## WebSocket usage

```json
{"action": "subscribe", "train_id": 12301}
{"action": "start_simulation", "train_id": 12301, "update_interval_seconds": 5}
{"action": "state_update", "state": {"train_id": 12301, "current_station": "PNBE", ...}}
{"action": "stop_simulation"}
```

## Tests

```bash
cd .. && pytest backend/tests/test_api.py backend/tests/test_api_websocket.py -v
```

## Environment

Copy `.env.example` to `.env`. Key variables:

- `ML_MODEL_PATH` — path to `xgboost_eta_v1.joblib`
- `CORS_ORIGINS` — comma-separated frontend URLs
- `DATA_RAW_PATH` / `DATA_PROCESSED_PATH` — metadata and training data
