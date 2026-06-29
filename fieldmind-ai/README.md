# FieldMind AI — POC

A working, demoable proof-of-concept of the **AI-powered Field Service Optimization &
Intelligent Dispatch** platform described in the design package (`../00-README.md` …
`../14-Future-Roadmap.md`). It exercises the full loop end-to-end:

> **understand → predict → optimize → explain → adapt**

across 3 verticals (telecom / HVAC / utilities) on realistic seeded data.

This is a pragmatic **modular monolith** (one FastAPI app), which the
[implementation plan](../10-POC-Implementation-Plan.md) explicitly blesses for a fast POC,
preserving the microservice boundaries from the [architecture](../03-System-Architecture.md).

---

## What's implemented

| Design doc | Implemented here |
|---|---|
| 04-AI · AI Dispatcher Agent | `app/ai/agent.py` — NLU triage + classification (Claude tool-calling when a key is set, deterministic keyword classifier otherwise) |
| 04-AI · ML models | `app/ai/ml.py` — duration / SLA-breach / skill / parts / priority (calibrated heuristics; trains a GBR duration model when scikit-learn is present) |
| 04-AI · Optimizer | `app/ai/optimizer.py` — hard-constraint filtering + weighted objective; OR-Tools CP-SAT batch when installed, greedy-weighted otherwise |
| 04-AI · RAG / Explainability | `app/ai/explain.py` + `app/ai/rag.py` — grounded "Why this tech?" that **cites retrieved sources** (tech profiles + similar resolved cases + SLA policies) via Chroma (offline embedding) or an in-memory cosine fallback; copilot + AI-drafted reports |
| 05-DB · Data model + object store | `app/models.py` (operational schema; SQLite default, `DATABASE_URL` → Postgres+PostGIS) + `app/storage.py` (photo/signature object store) |
| 06-API · REST + WebSocket | `app/api/*` — customer / dispatcher / technician / AI / analytics / admin + `/ws`; includes multipart **photo/attachment upload** |
| 10-POC · Synthetic data | `app/seed.py` — geography, ~80 techs, ~700 historical WOs, live morning queue, scripted disruptions, RAG index |
| 10-POC §4 · Before/After ROI | `app/services/baseline.py` — manual vs AI on the same workload |
| 11-Demo flow | **`frontend/`** — React + Vite + Tailwind console with a **MapLibre/Mapbox GL map**: dispatcher board + explainability drawer (with citations), customer portal w/ live map tracking, technician PWA (status + photo upload + AI report), analytics, demo control. (`web/` keeps a zero-build fallback served at `/legacy/`.) |

### Also implemented (PRD completion pass)

| Requirement | Where |
|---|---|
| FR-4.3 / 8.4 · **Route sequencing** + Gantt schedule | `app/services/schedule.py` + `Schedule` tab |
| FR-10.x / 11.6 · **Notification service** (AI-written, multi-channel, panel) | `app/services/notification.py` + `Notifications` tab |
| FR-2.5 · **Multi-visit** jobs · FR-1.4 **warranty** · FR-1.5 **customer-360** | `app/api/extra.py` |
| FR-9.4 · **Dynamic checklists** · FR-2.7 **WO templates** | `app/verticals.py` + `app/api/extra.py` |
| FR-7.4 **repeat-failure** · FR-7.5 **sentiment-from-text** · FR-7.6 **perf recompute** | `app/ai/ml.py` |
| FR-4.9 · **Emergency pre-emption** · UC-6 repeat-failure escalation · UC-24 sentiment recovery | `app/services/dispatch.py`, `app/api/customer.py` |
| FR-11.1 · **Google Maps** Distance-Matrix client (optional, with fallback) | `app/maps.py` |
| FR-12.3 / NFR-Sec1 · **Auth + RBAC** (JWT + per-persona scopes, optional via `AUTH_ENABLED`) | `app/auth.py` + `app/api/auth_routes.py` |
| FR-12.1 · **Editable config** (weights, autonomy, SLA targets) | `app/api/admin.py` |

**Still a separate (production-infra) track:** Postgres+PostGIS migration path is wired
(`DATABASE_URL`) but not the default; Kafka/durable bus, real CRM/ERP/IoT connectors,
OpenTelemetry, CI/CD, K8s/Helm, multi-tenancy, offline-PWA + push, and i18n remain to-do.

**Everything runs with zero external dependencies.** No Docker, no Postgres, no API keys
required. Optional upgrades (`requirements-optional.txt`) flip on the "real" Claude agent,
OR-Tools solver, trained ML models, and Chroma — the system degrades gracefully without them
(per ADR-8 and 10-POC §9).

---

## Quick start (Windows / PowerShell)

```powershell
cd AI-Dispatch-POC\fieldmind-ai
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

Or just run the helper: `./run.ps1`

## Quick start (macOS / Linux / Git-Bash)

```bash
cd AI-Dispatch-POC/fieldmind-ai
python -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/python -m uvicorn app.main:app --reload --port 8000   # or ./run.sh
```

Then open:

| URL | Surface |
|-----|---------|
| http://localhost:8000/app/ | **Dispatch console** (all personas as tabs) |
| http://localhost:8000/docs | OpenAPI / Swagger |
| http://localhost:8000/health | Health + mode (llm/heuristic, maps) |

The database **auto-seeds** on first boot, so the console is populated immediately.

### Frontend (React + Vite + Tailwind + MapLibre/Mapbox GL)

The console at `/app/` is served from a **pre-built** `frontend/dist`. To rebuild or develop it:

```bash
cd frontend
npm install
npm run build          # outputs frontend/dist → FastAPI serves it at /app/
# or, for hot-reload development against the running backend:
npm run dev            # http://localhost:5173  (proxies /api and /ws to :8000)
```

The map uses **MapLibre GL** (the open, API-compatible Mapbox GL engine) with tokenless
OpenStreetMap tiles. Set `VITE_MAPBOX_TOKEN` in `frontend/.env` to use Mapbox styles instead.
If `frontend/dist` is absent, FastAPI falls back to the zero-build console in `web/`.

### Optional upgrades

```bash
pip install -r requirements-optional.txt   # ortools, scikit-learn, anthropic, xgboost, chromadb
cp .env.example .env                        # add ANTHROPIC_API_KEY / GOOGLE_MAPS_API_KEY
```

With `ANTHROPIC_API_KEY` set, the agent badge flips to `agent: llm` and Claude performs the
language understanding + explanations. With `ortools` installed, the solver badge shows `cp-sat`.

---

## Running the demo (matches [11-Demo-Flow](../11-Demo-Flow-and-Customer-Journey.md))

1. **Customer Portal** → submit *"My internet has been down since this morning, no lights on the box."*
   Watch it get classified (network outage / fiber no-signal), priced (skill, ONT-200, 75 min, P2, SLA).
2. **Dispatcher Board** → the job carries an AI recommendation (**John D.**, ~93%). Open the
   **explainability drawer** for the grounded "why" + ranked alternatives.
3. **Override** to an alternative with a reason → logged as a learning signal + routes re-optimized.
4. **Technician PWA** → step the job En route → On site → In progress → Completed; tap **AI report**.
5. **Demo Control** → fire **Emergency (P1)**, **Traffic incident**, **Sick leave** → watch live re-optimization.
6. **Analytics / ROI** → the **Before vs After** table on the same workload.

One-click **Reset demo** (top-right) returns to a clean seeded state between runs.

---

## Test

```bash
./.venv/bin/python -m tests.smoke_test     # end-to-end (10-POC §10 Definition of Done)
```

## Re-seed manually / switch vertical

```bash
./.venv/bin/python -m app.seed --vertical hvac --reset
```

---

## Layout

```
fieldmind-ai/
├─ app/
│  ├─ main.py            FastAPI app, routers, WebSocket, static hosting, auto-seed
│  ├─ config.py          env-driven settings (all integrations optional)
│  ├─ db.py / models.py  SQLAlchemy engine + operational data model (05-DB)
│  ├─ verticals.py       telecom / hvac / utilities packs (skills, parts, SLA, taxonomy)
│  ├─ seed.py            synthetic data generator (10-POC §5)
│  ├─ realtime.py        WebSocket fan-out / event bus
│  ├─ timeutil.py        tz-normalization for the SQLite POC store
│  ├─ ai/                agent · ml · optimizer · explain  (the intelligence plane, 04-AI)
│  ├─ services/          dispatch orchestrator + before/after baseline (03-Arch §5/§6)
│  └─ api/               per-persona routers (06-API)
├─ web/                  zero-build console (HTML/CSS/JS, offline SVG map)
├─ tests/smoke_test.py   end-to-end demo-loop test
├─ docker-compose.yml    optional full stack (Postgres+PostGIS, Redis, MinIO, Chroma)
└─ requirements*.txt
```

*Numbers shown in the ROI view are computed by the platform on seeded data — they are
demonstration figures, not measured production results.*
