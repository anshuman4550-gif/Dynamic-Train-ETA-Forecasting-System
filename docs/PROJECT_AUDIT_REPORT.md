# PROJECT AUDIT REPORT

**Project:** SIH26028 — Dynamic Train ETA (Smart India Hackathon 2026)  
**Audit date:** 2026-09-02  
**Scope:** Read-only inspection of codebase, configs, tests, and deployed services  

**Deployed URLs verified:**
- Backend: https://sih-2026-project-1.onrender.com (`/health` → OK, `model_loaded: true`)
- Frontend: https://sih-2026-project-rust.vercel.app (configured via `frontend/.env.production`)

**Build/test status (local, read-only):**
- Frontend production build: PASS (820 KB JS bundle)
- Backend tests: 50 passed

---

## 1. PROJECT STRUCTURE

### Stack summary

| Layer | Technology |
|-------|------------|
| Frontend | React 19, TypeScript, Vite 8, Tailwind CSS v4, React Router v7 |
| Backend | Python 3.12, FastAPI, Uvicorn, Pydantic v2 |
| ML | XGBoost, scikit-learn, pandas, joblib |
| Real-time | FastAPI WebSockets + Python TrainSimulator |
| Database | SQLAlchemy + psycopg2 configured; not used at runtime |
| Auth | None |
| State (frontend) | React Context (RealtimeContext) + local component state |
| State (backend) | In-memory TrainStateStore + JSON files |
| Routing | / Predict, /passenger, /control-room |
| Deployment | Render (backend Web Service), Vercel (frontend static) |

### Architecture

```
Browser (Vercel SPA)
  ├── REST  → Render FastAPI (/api/v1/*, /health)
  ├── WS    → Render FastAPI (/api/v1/realtime)
  └── Static → /stations.json (Vercel public/)

Render FastAPI
  ├── JSON metadata (data/raw/*.json)
  ├── XGBoost model (ml/models/xgboost_eta_v1.joblib)
  ├── In-memory fleet state
  └── TrainSimulator (synthetic live movement)
```

### Unnecessary / duplicate / obsolete files

| Item | Location | Issue |
|------|----------|-------|
| frontend/src/App.css | Not imported | Dead Vite boilerplate |
| frontend/src/utils/demoEvents.ts | Mostly unused | Duplicates websocket.ts |
| useForecastRisk hook | hooks/useTrains.ts:38-62 | Never imported |
| get_db_session() | backend/app/deps.py | Never used |
| ErrorResponse schema | backend/app/schemas/common.py | Defined, unused |
| alembic dependency | backend/requirements.txt | No migrations folder |
| Duplicate stations.json | data/raw + frontend/public | Identical; drift risk |

---

## 2. FUNCTIONALITY AUDIT

| Feature | Status | Problem | Severity | Recommended Fix |
|---------|--------|---------|----------|-----------------|
| Predict ETA (POST /predict) | Works | Render cold start can timeout | HIGH | Loading timeout UX; keep-alive |
| Train list / detail | Works | FileNotFoundError → 500 if JSON missing | MEDIUM | Return 503 with clear message |
| REST forecast | Works | Missing upcoming_stations vs POST /predict | LOW | Align response schemas |
| Risk assessment | Works | Heuristic thresholds not calibrated | LOW | Document as demo |
| Model metrics panel | Works | "MODEL READY" when metrics fetch fails | MEDIUM | Derive status from metrics |
| WebSocket realtime | Works | Sync ML blocks event loop | HIGH | asyncio.to_thread for inference |
| Passenger view | Works | Duplicate train ID state | LOW | Use context only |
| Control Room fleet grid | Works | Row click not keyboard-accessible | MEDIUM | Add keyboard handlers |
| Event simulation | Works (demo) | Simulated data by design | LOW | Keep disclaimer |
| Railway map | Works | fitBounds every render | MEDIUM | Memoize positions |
| Database persistence | N/A | State lost on restart | MEDIUM | Document or implement later |
| Authentication | N/A | None on public API | HIGH | Acceptable for demo |

---

## 3. BUG & ERROR AUDIT

### Confirmed bugs

| File | Problem | Severity | Fix |
|------|---------|----------|-----|
| realtime.py:71-76 | Sync ML in async handlers | HIGH | asyncio.to_thread |
| realtime.py:105 | Exception strings to WS clients | HIGH | Generic client messages |
| realtime.py:243-256 | Uncaught TrainNotFoundError | MEDIUM | try/except |
| route_forecast_service.py:34-37 | Silent wrong station index | MEDIUM | Raise or warn |
| route_forecast_service.py:57 | No delay propagation | HIGH | Accumulate per segment |
| route_forecast_service.py:70 | Corrupts _last_forecast trend | MEDIUM | Snapshot engine state |
| forecast_service.py:137-142 | speed_restriction lost after tick | MEDIUM | Map from simulator state |
| PassengerHeader.tsx:21-22 | Identical ternary branches | LOW | Fix copy |
| ControlRoomView.tsx:34-35 | Swallowed errors | MEDIUM | Show ErrorAlert |
| RailwayMap.tsx:33-40 | fitBounds every render | MEDIUM | Memoize positions |
| useTrains.ts:25-33 | Fetch race conditions | MEDIUM | AbortController |
| trains.py:23 | Unhandled FileNotFoundError | MEDIUM | Exception handler |

---

## 4. FRONTEND AUDIT

**Strengths:** Cohesive Tailwind UI, reusable components, centralized api.ts/env.ts, good empty/loading states on Predict page.

**Gaps:**
- No route-level code splitting (820 KB bundle)
- RealtimeContext re-renders all consumers on every WS tick
- ErrorAlert/LoadingSpinner lack ARIA roles
- Fleet grid not keyboard accessible
- Control Room silently fails on stations/metrics load
- No mobile nav collapse

**Meaningful optimizations:** Lazy-load routes, memoize map positions, split context or use selectors.

---

## 5. BACKEND / API AUDIT

**Endpoints:** GET /health, GET/POST /api/v1/*, WS /api/v1/realtime — all functional.

**Weaknesses:** No auth, no rate limiting, no global exception handlers, open WebSocket simulation, /docs exposed in production, WS validation weaker than REST.

**Tests:** 50 passed covering core REST and basic WebSocket.

---

## 6. DATABASE AUDIT

Database layer is scaffolding only. No schema, no migrations, no route uses get_db(). PostgreSQL only probed in /health. In-memory state lost on restart. No action required until persistence is implemented.

---

## 7. SECURITY AUDIT

| Check | Finding | Severity |
|-------|---------|----------|
| Hardcoded secrets | None found | OK |
| .env committed | Not committed | OK |
| Authentication | Missing | HIGH (public prod) |
| CORS | Permissive (*.vercel.app + credentials) | MEDIUM |
| Rate limiting | None | MEDIUM |
| WS abuse | Unauthenticated simulation | MEDIUM |
| npm audit | 0 vulnerabilities | OK |
| Debug exposure | /docs, WS error strings | MEDIUM |

No SECRET FOUND requiring immediate rotation.

---

## 8. ENVIRONMENT & DEPLOYMENT AUDIT

**Deploy as:** Separate Vercel (frontend static) + Render (backend Web Service) — correct setup.

**Render backend settings:**
- Build: bash build.sh
- Start: bash start.sh
- Health: /health
- PYTHON_VERSION=3.12.0

**Vercel frontend settings:**
- Root: frontend
- Build: npm run build
- Output: dist
- VITE_API_BASE_URL=https://sih-2026-project-1.onrender.com

**Production risks:** Render free-tier cold start (30-60s), hardcoded URL in .env.production requires rebuild to change backend.

---

## 9. PERFORMANCE AUDIT

| Issue | Benefit if fixed |
|-------|------------------|
| Sync ML in async handler | Stable latency for all clients |
| 820 KB single bundle | Faster first paint with code splitting |
| feature_builder JSON reload | Faster predictions under load |
| Render cold starts | Consistent response times |
| Triple listTrains() fetch | Fewer API calls with shared cache |

---

## 10. CODE QUALITY — Score: 7 / 10

**Strengths:** Clear module boundaries, typed frontend, centralized API client, 50 backend tests, consistent naming.

**Weaknesses:** Dead code, duplicate logic, magic numbers, TypeScript strict mode off, some large components.

---

## 11. DEPENDENCIES

**Frontend:** All deps used. recharts + leaflet are heavy — lazy-load candidates. npm audit: 0 vulnerabilities.

**Backend:** alembic unused (no migrations). sqlalchemy/psycopg2 configured but unused. Dev deps correctly excluded from requirements-prod.txt.

---

## 12. USER EXPERIENCE AUDIT

Disclaimer banner sets expectations well. Predict flow is clear. Render cold start may confuse users. Control Room hides some failures. Mobile header may crowd. "MODEL READY" misleading when metrics fail.

---

## 13. SCALABILITY

In-memory state and sync ML are bottlenecks at scale. JSON files fine for 10 trains. Single Render instance cannot horizontally scale in-memory state. PostgreSQL not used yet — add when persistence needed.

---

## 14. OVERALL PROJECT SCORES

| Category | Score / 10 |
|----------|------------|
| Architecture | 7.0 |
| Code Quality | 7.0 |
| Functionality | 7.5 |
| Performance | 6.0 |
| Security | 4.5 |
| UX/UI | 7.5 |
| Accessibility | 5.0 |
| Scalability | 5.5 |
| Deployment | 7.5 |
| Maintainability | 7.0 |
| **Overall** | **6.8** |

---

## 15. PRIORITY FIX LIST

### P0 — Critical
- Sync ML blocks async event loop (realtime.py)
- Render cold start breaks first-use UX

### P1 — High
- Exception details leaked over WS
- No auth on public API/WS
- Multi-station delay not propagated
- CORS overly permissive
- Silent error swallowing in Control Room

### P2 — Medium
- WS invalid train_id crashes handler
- Fetch race conditions
- Map fitBounds every render
- No code splitting
- ModelInfoPanel always "READY"
- Duplicate stations.json

### P3 — Low
- Dead code cleanup
- PassengerHeader ternary bug
- TypeScript strict mode
- REST forecast schema mismatch

---

## 16. TOP 10 IMPROVEMENTS

1. Async-safe ML (asyncio.to_thread) — Impact: High, Difficulty: Medium
2. Render cold-start UX + keep-alive — Impact: High, Difficulty: Low
3. Fix route delay propagation — Impact: High, Difficulty: Medium
4. Rate limit / auth on WS simulate — Impact: High, Difficulty: Medium
5. Route-level code splitting — Impact: Medium, Difficulty: Medium
6. Cache JSON loaders in feature_builder — Impact: Medium, Difficulty: Low
7. Restrict CORS to exact Vercel origin — Impact: Medium, Difficulty: Low
8. Shared train list cache — Impact: Medium, Difficulty: Medium
9. Memoize RailwayMap positions — Impact: Low, Difficulty: Low
10. Remove dead code — Impact: Low, Difficulty: Low

---

## 17. FINAL RECOMMENDATION

### MUST FIX BEFORE PRODUCTION (beyond demo)
1. Async-safe ML execution in WebSocket handlers
2. Cold-start handling (Render tier or UX timeouts)
3. Rate limiting / basic auth if API stays public
4. Stop leaking exception strings over WebSocket

### SHOULD FIX SOON
1. Route forecast delay propagation
2. Control Room silent error handling
3. CORS tightening
4. Frontend route code splitting
5. Fetch race-condition guards

### CAN IMPROVE LATER
1. PostgreSQL persistence
2. Dead code cleanup
3. TypeScript strict mode
4. Accessibility polish
5. Alembic migrations (when DB is used)

### DO NOT CHANGE
- Overall UI design and page structure
- Simulator/demo architecture
- XGBoost ML pipeline
- Centralized api.ts / env.ts
- Separate Vercel + Render deployment
- Synthetic data disclaimer
- RealtimeContext pattern (optimize later, don't rewrite)

---

## Appendix: Environment Variables

**Vercel (frontend):**
```
VITE_API_BASE_URL=https://sih-2026-project-1.onrender.com
VITE_WS_URL=wss://sih-2026-project-1.onrender.com/api/v1/realtime (optional)
```

**Render (backend):**
```
PYTHON_VERSION=3.12.0
CORS_ORIGINS=https://sih-2026-project-rust.vercel.app,http://localhost:43124,http://127.0.0.1:43124
DATABASE_URL=... (optional — not used by routes today)
```

---

*End of audit. No files were modified during the original review.*
