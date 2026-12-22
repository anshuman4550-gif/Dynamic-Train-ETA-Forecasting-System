# Deployment Guide — Vercel (frontend) + Render (backend)

## Live URLs

| Service | URL |
|---------|-----|
| **Backend (Render)** | https://sih-2026-project-1.onrender.com |
| **Frontend (Vercel)** | https://sih-2026-project-rust.vercel.app |
| **Health check** | https://sih-2026-project-1.onrender.com/health |
| **WebSocket** | wss://sih-2026-project-1.onrender.com/api/v1/realtime |

## Architecture

```
Browser → Vercel (static React SPA)
Browser → Render (FastAPI REST + WebSocket + XGBoost ML)
```

- **No database required** for current functionality (PostgreSQL is optional; health check only).
- **No authentication** — open prototype API.
- Train metadata and ML run on Render; station map icons use static `frontend/public/stations.json`.

---

## Backend — Render Web Service

Your backend is deployed at **https://sih-2026-project-1.onrender.com**.

### Render settings

| Setting | Value |
|---------|--------|
| **Service type** | Web Service |
| **Root Directory** | *(blank — full repo root)* |
| **Build Command** | `bash build.sh` |
| **Start Command** | `bash start.sh` |
| **Health Check Path** | `/health` |

### Render environment variables

| Key | Value |
|-----|--------|
| `PYTHON_VERSION` | `3.12.0` |
| `CORS_ORIGINS` | `https://sih-2026-project-rust.vercel.app,http://localhost:43124,http://127.0.0.1:43124` |

Optional (defaults work without these):

| Key | Purpose |
|-----|---------|
| `DATABASE_URL` | PostgreSQL — **not used by API routes today** |
| `LOG_LEVEL` | Logging verbosity |

### Verify backend

```bash
curl https://sih-2026-project-1.onrender.com/health
curl https://sih-2026-project-1.onrender.com/api/v1/trains
```

Expected health response: `"status":"ok"`, `"model_loaded":true`.

---

## Frontend — Vercel Static Site

### Vercel project settings

| Setting | Value |
|---------|--------|
| **Root Directory** | `frontend` |
| **Build Command** | `npm run build` |
| **Output Directory** | `dist` |
| **Framework** | Vite |

### Vercel environment variables

The repo includes `frontend/.env.production` with the Render URL, so **Vercel builds should work without manual env vars**. To override or set explicitly in the Vercel dashboard:

| Variable | Value |
|----------|--------|
| `VITE_API_BASE_URL` | `https://sih-2026-project-1.onrender.com` |
| `VITE_WS_URL` | *(optional)* `wss://sih-2026-project-1.onrender.com/api/v1/realtime` |

**Redeploy** Vercel after changing env vars.

### Why you saw 404 on `/api/v1/*`

Vercel hosts **only the React frontend**. Without `VITE_API_BASE_URL`, the browser calls the Vercel domain for API routes → **404**. With the env var set, requests go to Render.

---

## Local development

```bash
# Terminal 1 — backend (from repo root)
bash start.sh

# Terminal 2 — frontend
cd frontend && npm run dev
```

Open http://127.0.0.1:43124. Leave `VITE_*` unset locally — Vite proxies `/api` and `/health` to port 43123.

---

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| 404 on API from Vercel | Set `VITE_API_BASE_URL` and redeploy Vercel |
| WebSocket disconnected | Ensure `wss://sih-2026-project-1.onrender.com/api/v1/realtime`; Render free tier cold-starts (~30s) |
| CORS error | Add your Vercel URL to Render `CORS_ORIGINS` |
| Red "Backend not configured" banner | `VITE_API_BASE_URL` missing at build time — redeploy with `.env.production` or Vercel env |
| `model_loaded: false` | Ensure `ml/models/xgboost_eta_v1.joblib` is in the repo |

---

## Database (optional — not required)

The app uses in-memory state and JSON files. PostgreSQL is configured but **no routes persist data**. Skip database setup unless you add persistence later.

If you add PostgreSQL on Render later:

1. Create a Render PostgreSQL instance.
2. Set `DATABASE_URL` on the Web Service.
3. Add SQLAlchemy models and migrations (not implemented yet).
