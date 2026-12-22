# SIH26028 — Dynamic Forecast of Expected Time of Arrival (ETA) for Coaching Trains
[![Live Demo](https://img.shields.io/badge/Live_Demo-Visit_Website-success?style=for-the-badge&logo=vercel)](https://sih-2026-project-rust.vercel.app/passenger)
**Smart India Hackathon 2026**

A production-style prototype that dynamically predicts station-wise ETA for Indian Railways coaching trains using historical running data, timetable information, current train state, and operational factors.

## What this project does

This is **not** a "Where is My Train" clone. The core focus is:

1. **Dynamic station-wise ETA prediction** — recalculated as new data arrives
2. **Future delay prediction** — forecast delays at upcoming stations
3. **Delay propagation and recovery** — model how delays spread or recover along a route
4. **Prediction confidence** — ETA ranges and confidence scores
5. **Explainable ETA changes** — contributing factors for each prediction
6. **Control-room decision support** — multi-train risk and alert views
7. **Integration-ready APIs** — REST and WebSocket endpoints for apps and dashboards

## Technology stack

| Layer | Stack |
|-------|-------|
| Backend | Python 3.11+, FastAPI, Pydantic, SQLAlchemy, PostgreSQL |
| ML | Pandas, NumPy, Scikit-learn, XGBoost |
| Frontend | React, Vite, TypeScript, Tailwind CSS, Recharts, Leaflet |
| Real-time | FastAPI WebSockets, Python train simulator |

## Project structure

```
├── backend/          # FastAPI application, services, ML inference
├── frontend/         # React dashboard (Passenger + Control Room views)
├── data/             # Raw, processed, and sample datasets
├── ml/               # Training pipeline, notebooks, model artifacts
├── simulator/        # Real-time train movement and event simulator
├── docs/             # Architecture, API, and ML pipeline documentation
└── docker/           # Container configuration
```

## Development phases

| Phase | Scope | Status |
|-------|-------|--------|
| 1 | Project structure, environment, data inspection | Done |
| 2 | Data cleaning and preprocessing | Done |
| 3 | EDA and baseline ETA | Done |
| 4 | ML ETA model (XGBoost) | Done |
| 5 | Model evaluation | Done |
| 6 | Dynamic prediction engine | Done |
| 7 | Real-time simulator | Done |
| 8 | FastAPI backend | Done |
| 9 | React dashboard | Done |
| 10 | Integration, testing, and demo | Pending |

## Getting started (Phase 1)

### Prerequisites

- Python 3.11+
- Git

### Backend environment

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://127.0.0.1:43124 — Passenger view (`/`) and Control Room (`/control-room`). Vite proxies API and WebSocket to the backend on port 43123.

Start the backend first:

```bash
cd backend
source .venv/bin/activate
PYTHONPATH=/workspace:/workspace/backend uvicorn app.main:app --host 0.0.0.0 --port 43123
```

See [`frontend/README.md`](frontend/README.md) for dashboard details.

### Data

Place your railway datasets in `data/raw/`. See [`data/README.md`](data/README.md) for required fields, schema mapping, and placement instructions.

**Important:** This project does not ship fabricated historical railway data. Real datasets must be provided by the team. Simulated values are used only for real-time fields unavailable in historical data, and are clearly labeled as such.

## Data sources

The system is designed to work with:

- **Historical train running records** — actual vs scheduled arrival/departure
- **Timetable data** — scheduled times and station sequences
- **Operational factors** — congestion, weather, speed restrictions (when available)

Unavailable fields are documented in `data/README.md` and handled via schema mapping or controlled simulation.

## Production deployment

| Service | URL |
|---------|-----|
| Backend (Render) | https://sih-2026-project-1.onrender.com |
| Frontend (Vercel) | https://sih-2026-project-rust.vercel.app |

Full setup instructions: [`docs/DEPLOY.md`](docs/DEPLOY.md).

## License

Academic / SIH project — license TBD by team.
