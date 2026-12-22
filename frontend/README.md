# Frontend — SIH26028 Train ETA Dashboard

React dashboard for dynamic train ETA forecasting (Passenger + Control Room views).

> **DEMO / SIMULATED data** — not official Indian Railways live operational feed.

## Stack

- React + TypeScript + Vite
- Tailwind CSS v4
- Recharts (delay charts)
- Leaflet / OpenStreetMap (route map)
- FastAPI backend + WebSocket

## Setup

```bash
cd frontend
npm install
```

Ensure backend is running on port **43123**:

```bash
cd ../backend
PYTHONPATH=/workspace:/workspace/backend uvicorn app.main:app --host 0.0.0.0 --port 43123
```

## Run dev server

```bash
npm run dev
```

Open http://127.0.0.1:43124 — Vite proxies `/api` and WebSocket to the backend.

## Views

| Route | Description |
|-------|-------------|
| `/` | **Predict ETA** — input form, predict button, results, model metrics |
| `/passenger` | Live passenger view — WebSocket ETA, map, demo events |
| `/control-room` | Fleet overview, alerts, critical sections, charts |

## Demo event panel

Simulated events (not live telemetry): Normal, Congestion, Speed Restriction, Unscheduled Stop, Clear Congestion.

Each event sends a WebSocket `state_update` → backend ML re-predicts → ETA updates on screen.

## Build

```bash
npm run build
```
