# FieldMind AI

**An AI decision layer for field-service operations.** FieldMind sits on top of the systems an
operator already runs (SCADA / asset-performance in renewable O&M; CAFM / BMS / helpdesk in
facilities) and automates the three decisions those systems leave to a human:

1. **Understand** every incoming work order — alarm, ticket or call → asset, fault, priority, skills, parts, SLA, business impact.
2. **Dispatch** the right technician — hard-filtered on certification / zone / shift / parts, then ranked on travel, SLA risk, criticality, workload, first-time-fix and skill.
3. **Reschedule** dynamically — re-plan on emergency, decline or delay; declines auto-reassign.

Plus **alarm/ticket correlation** ("one outage, not fifty tickets") and **dashboards with a full
decision audit trail**. Design rule: *the LLM narrates, a deterministic optimiser decides.*

The same product serves multiple industries through **domain packs**, switchable live:
`renewable` (Vena Energy), `facilities` (Alghanim), and a `telecom` baseline.

---

## Quick start — clone to running (Docker, recommended)

**Prerequisite:** [Docker Desktop](https://www.docker.com/products/docker-desktop/) with Compose v2
(`docker compose version` should work). Nothing else is required for this path — no Python, Node, or
manual `.env`; the compose file ships with sensible defaults.

```bash
# 1. clone
git clone https://github.com/Suraj00007/FieldMind-AI-POC-.git
cd FieldMind-AI-POC-

# 2. start the whole stack (Postgres + Redis + API + workers + frontend)
docker compose --profile app up -d --build

# 3. generate the demo world (technicians, plants/buildings, work orders, alarms)
docker compose --profile app exec api python -m scripts.seed
```

Then open:

| What | URL | Login |
|---|---|---|
| **Dispatcher console** | http://localhost:5173 | `demo@fieldmind.local` / `demo` |
| **Technician PWA** | http://localhost:5173/t | `tech@fieldmind.local` / `demo` |
| **API + Swagger** | http://localhost:8080/docs | — |

That's it — a fresh clone runs exactly what you see in the demo. The API applies its database
migrations automatically on start; `/health` and `/ready` are the liveness/readiness probes.

**Stop / wipe:**
```bash
docker compose --profile app down       # stop (keeps data)
docker compose --profile app down -v    # stop and wipe the database volume
```

---

## Switching the client (domain)

The app starts on **Vena (renewable)** by default. Two ways to switch:

- **In the UI:** use the **Client** dropdown in the dispatcher toolbar — it re-seeds the chosen
  client's world in a few seconds (Vena / Alghanim / Telecom).
- **At deploy time:** edit `DOMAIN` in `docker-compose.yml` (under `x-backend-env`):
  ```yaml
  DOMAIN: facilities     # renewable (Vena) | facilities (Alghanim) | telecom
  ```
  then `docker compose --profile app up -d` and re-run the seed.

Each domain is a separate seeded world (different assets, skills, SLAs, branding). Re-seeding is
deterministic (`OPTIMIZER_SEED=42`), so the hero scenarios — the Vena inverter shutdown and the
Al Razi Hospital cooling failure — are always present and stable.

---

## The demo path (same six screens for either client)

1. **Queue** — work already understood, prioritised and routed, each row with an SLA timer.
2. **Understanding (Agent 1)** — open the hero **P1**; review asset, priority + drivers, SLA from
   policy, skills, parts, business impact, dispatch readiness → **Confirm & dispatch**.
3. **Dispatch (Agent 2)** — "N of M eligible · feasibility eliminated the rest"; ranked technicians
   with sub-score bars + "why this pick"; toggle Balanced / SLA-first / Travel-first → **Confirm & lock slot**.
4. **Technician PWA** (`/t`) — Accept → status stepper (en route → on site → done), or **Decline → auto-reassign**.
5. **Schedule → Inject P1 emergency (Agent 3)** — ranked re-plan options; **Apply** re-books live.
6. **Incidents → Simulate mass outage** — an alarm storm collapses into one correlated incident.
7. **Metrics** — before/after KPIs and the decision **audit trail**.

Per-client hero ticket: **Vena** → *Inverter high-temperature shutdown*; **Alghanim** →
*AC not cooling, Ward 3, Al Razi Hospital* (hospital-tier 15-minute SLA, life-safety).

---

## Native development (optional — faster iteration)

Prerequisites: **Python 3.12**, **Node 22**, Docker (for Postgres + Redis only).

```bash
docker compose up -d                          # just Postgres + Redis

# backend
cd backend
python -m venv .venv && .\.venv\Scripts\Activate.ps1   # (PowerShell) or: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env                          # (Windows) or: cp .env.example .env
alembic upgrade head
python -m scripts.seed
uvicorn app.main:app --port 8080

# workers (separate terminals, venv active)
python -m app.workers.correlation_worker
python -m app.workers.disruption_worker

# frontend (separate terminal)
cd frontend
npm install
npm run dev                                     # http://localhost:5173 (proxies /api)
```

---

## Tests

```bash
cd backend
python -m pytest tests --ignore=tests/integration -q          # 57 unit / bug-guard tests (no infra)

# integration tests need Postgres (a fieldmind_test database):
$env:DATABASE_URL="postgresql+psycopg://fieldmind:change-me@localhost:5432/fieldmind_test"
python -m pytest tests/integration -q                          # 5 API tests
alembic check                                                  # migration-drift guard

cd ../frontend
npm run build                                                  # strict tsc + vite build
```

CI (`.github/workflows/ci.yml`) runs all of this on every push.

---

## Project structure

```
FieldMind-AI-POC-/
├── docker-compose.yml          # Postgres + Redis (default) · full stack (--profile app)
├── backend/                    # FastAPI + optimiser + agents + workers + Alembic + tests
│   ├── app/
│   │   ├── agents/             # Agent 1 understanding · Agent 2 dispatch · Agent 3 reschedule
│   │   ├── optimizer/          # feasibility filter + weighted scoring + solver
│   │   ├── domains/            # domain packs: base · telecom · renewable · facilities
│   │   ├── services/           # llm · correlation · assignments · maps · events
│   │   ├── workers/            # correlation · disruption · sla-timer
│   │   ├── main.py repo.py models.py schemas.py auth.py config.py middleware.py
│   ├── alembic/                # migrations (schema source of truth)
│   ├── scripts/                # init_db.py, seed.py
│   └── tests/                  # unit + bug-guard + integration + domain-pack tests
├── frontend/                   # React 18 + Vite + TS + Tailwind (dispatcher + technician PWA)
├── deliverables/               # client docs: Concept, Architecture, POC Package, GTM deck, case studies
└── *.md                        # engineering specs the POC was built from
```

---

## Configuration (`docker-compose.yml` env or `backend/.env`)

| Key | Default | Notes |
|---|---|---|
| `DOMAIN` | `renewable` | active client: `renewable` · `facilities` · `telecom` |
| `LLM_MODE` | `stub` | `stub` (offline, deterministic) · `anthropic` (set `ANTHROPIC_API_KEY`) · `ollama` |
| `AUTO_REASSIGN_ON_DECLINE` | `true` | auto-assign the next-best engineer when a technician declines |
| `AUTO_CREATE_TABLES` | `false` (compose) | API runs `alembic upgrade head` instead |
| `OPTIMIZER_SEED` | `42` | reproducible synthetic world |
| `CORS_ORIGINS` | `http://localhost:5173` | comma-separated allowlist |
| `RATE_LIMIT_PER_MIN` | `0` | 0 = off |
| `USE_GOOGLE_MAPS` | `false` | haversine fallback by default |
| `DEMO_MODE` | `true` | demo controllers + demo-login fallback |

---

## What's built

AI work-order understanding · intelligent dispatch · dynamic rescheduling with auto-reassign · alarm
correlation · dispatcher console · technician PWA · executive dashboard + audit trail · three domain
packs (Vena / Alghanim / Telecom) with a live switch. Future phases: predictive maintenance and
seasonal capacity planning.

## Documentation

- **Run / build details:** [GETTING_STARTED.md](GETTING_STARTED.md)
- **Domain-pack mechanism:** [domain_packs.md](domain_packs.md)
- **Client deliverables** (Concept, Architecture, POC Package, GTM deck, case studies): [deliverables/](deliverables/)
- **Engineering specs** the POC was built from: `00_canonical_decisions.md` … `05_ai_optimization.md`, `BUILD_PLAN.md`, `testing.md`, etc.

## Honest production boundary

Three components are deliberately POC-grade with an already-designed upgrade: **understanding**
(deterministic rules today → Claude LLM in production, path implemented), **maps/ETA** (straight-line
→ drive-time routing), and the **event bus / vector store** (Redis pub-sub + ChromaDB → managed
services). The decision engine, state machine, SLA policy lookup and audit trail are production-grade
today. See the [Architecture Document](deliverables/02_Architecture_Document.md) for details.
