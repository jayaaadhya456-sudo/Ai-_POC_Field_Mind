# FieldMind — Getting Started

This repo contains the **built, runnable, production-hardened** product described
in the `docs` markdown set. It carries a synthetic telecom work order through
**Understanding → Dispatch → Reschedule**, fires **NOC alarm correlation** on a
mass outage, shows it through a **dispatcher dashboard**, and lets field engineers
work jobs on a **technician PWA**.

```
POC/
├── docker-compose.yml          # Postgres + Redis (default) · full stack (--profile app)
├── backend/                    # FastAPI + optimizer + agents + workers + Alembic + tests
│   ├── app/                    # config, db, models, schemas, auth, middleware,
│   │                           #   optimizer/, agents/, services/, workers/, main.py
│   ├── alembic/                # migrations (schema source of truth)
│   ├── scripts/                # init_db.py, seed.py
│   ├── tests/                  # 51 unit/bug-guard + 3 integration tests
│   └── Dockerfile
├── frontend/                   # React 18 + Vite + TS + Tailwind (dispatcher + technician PWA)
│   ├── tests/smoke.e2e.ts      # Playwright E2E smoke
│   └── Dockerfile + nginx.conf
├── .github/workflows/ci.yml    # backend tests + migration drift guard + frontend build + E2E
└── docs/ (the *.md files)      # the source specification this was built from
```

---

## Option A — run the whole stack in Docker (one command)

```powershell
docker compose --profile app up -d --build
docker compose --profile app exec api python -m scripts.seed   # generate the world
```

Then open:
- **Dispatcher**: <http://localhost:5173>  (login `demo@fieldmind.local` / `demo`)
- **Technician PWA**: <http://localhost:5173/t>  (pick a technician, or log in as `tech@fieldmind.local` / `demo`)
- **API + Swagger**: <http://localhost:8080/docs>

This runs Postgres, Redis, the API (which applies Alembic migrations on start),
both workers, and the nginx-served frontend. `/health` and `/ready` are the
liveness/readiness probes.

Stop it: `docker compose --profile app down`  (add `-v` to wipe data).

## Option B — native dev loop (faster iteration)

```powershell
docker compose up -d                       # just Postgres + Redis

cd backend
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
alembic upgrade head                       # or: python -m scripts.init_db
python -m scripts.seed
uvicorn app.main:app --port 8080           # API

# workers (separate terminals, venv active)
python -m app.workers.correlation_worker
python -m app.workers.disruption_worker

cd frontend
npm install
npm run dev                                # http://localhost:5173 (proxies /api)
```

---

## The demo path (UI)

1. **Queue** — ~200 mixed-language orders with confidence chips → click the German LOS ticket.
2. **Understanding** — `CONN.OPT.LOS`, P1 with drivers, SLA from the policy table, FTTH/OTDR skills, network impact, dispatch readiness → **Confirm & dispatch**.
3. **Dispatch** — "N of M eligible", ranked technicians with sub-score bars + a grounded reason (try Balanced / SLA-first / Travel-first) → **Confirm & lock slot**.
4. **Technician PWA** (`/t`) — Accept the job, advance the status stepper (en route → on site → done), record the outcome. **Decline** fires a disruption event.
5. **Schedule** — **Inject P1 emergency** → Agent 3 trade-off option(s) → **Apply**.
6. **Incidents** — six alarms + linked tickets collapse into **one major incident**.
7. **Metrics** — before/after KPIs, headline truck-roll savings, replayable decision audit.

Demo logins: `demo@fieldmind.local` (dispatcher) · `tech@fieldmind.local` (technician) · `admin@fieldmind.local` (admin) — all password `demo`.

---

## Tests

```powershell
cd backend; .\.venv\Scripts\Activate.ps1
python -m pytest tests --ignore=tests/integration -q      # 51 unit/bug-guard tests (no infra)
$env:DATABASE_URL="postgresql+psycopg://fieldmind:change-me@localhost:5432/fieldmind_test"
python -m pytest tests/integration -q                     # 3 API integration tests (needs Postgres)
alembic check                                             # migration drift guard

cd frontend
npm run build                                             # strict tsc + vite build
npm run test:e2e                                          # Playwright (needs API + dev server up)
```

CI (`.github/workflows/ci.yml`) runs all of this on every push.

---

## What's production-hardened

- **Migrations**: Alembic owns the schema (`alembic upgrade head`); CI fails on model drift (`alembic check`).
- **Auth**: bcrypt-hashed users in a `users` table + signed JWT; RBAC (`dispatcher`/`technician`/`admin`). Demo accounts still work in `DEMO_MODE`.
- **Containers**: backend + frontend Dockerfiles; one-command full stack via the `app` compose profile; nginx serves the SPA and proxies `/api`.
- **Observability**: structured JSON request logging with a per-request id, a consistent `{error:{code,message,details}}` envelope, `/health` + `/ready` probes.
- **Security**: env-driven CORS lockdown, security headers, optional per-IP rate limiting (`RATE_LIMIT_PER_MIN`).
- **Determinism**: `OPTIMIZER_SEED=42` + an on-disk LLM response cache make demos reproducible.
- **Resilience**: feasibility-infeasibility handled safely, Redis reconnect/backoff in the worker, Maps haversine fallback, a React error boundary.

## Configuration (`backend/.env`)

| Key | Default | Notes |
|---|---|---|
| `DOMAIN` | `telecom` | industry pack — `telecom` · `renewable` (Vena) · `facilities` (Alghanim). Switch and re-seed to re-skin the whole product |
| `LLM_MODE` | `stub` | `stub` (offline) · `anthropic` (set `ANTHROPIC_API_KEY`) · `ollama` |
| `AUTO_CREATE_TABLES` | `true` | set `false` in prod and rely on Alembic |
| `CORS_ORIGINS` | `*` | comma-separated allowlist in prod |
| `RATE_LIMIT_PER_MIN` | `0` | 0 = off; e.g. `120` to cap req/min/IP |
| `USE_GOOGLE_MAPS` | `false` | haversine fallback by default |
| `DEMO_MODE` | `true` | enables demo controllers + demo-login fallback |
| `AUTO_REASSIGN_ON_DECLINE` | `true` | on decline/no-ack, auto-assign the next-best eligible technician down the ranking; `false` returns the job to the queue |

## Honest production boundary

The architecture is faithful; three components are deliberately POC-grade and get
re-platformed for real production (see `docs/02_architecture.md §8`): the **event
bus** (Redis pub/sub → Azure Service Bus / Kafka), the **vector store** (ChromaDB →
pgvector / managed), and **Maps** (haversine → full Google Maps). True production
deployment also needs your own cloud environment, managed datastores, a security
review, and real customer-data handling per the GDPR/AI-Act notes in the docs —
the code side is hardened; the infra/deploy side is yours to own.
