# Implementation Guide — FieldMind AI

How to build the POC in a sequence that compiles and demos at every checkpoint, with the pitfalls that cause bugs called out up front.

---

## 1. Repository layout

```
fieldmind/
├── docker-compose.yml
├── .env.example
├── backend/
│   ├── pyproject.toml
│   ├── alembic/                  # migrations
│   ├── app/
│   │   ├── main.py               # FastAPI app + routers
│   │   ├── config.py             # pydantic-settings (env); refuses start on missing keys / bad weights
│   │   ├── db.py                 # SQLAlchemy engine/session
│   │   ├── models/               # ORM (mirror 03)
│   │   ├── schemas/              # Pydantic v2 contracts (mirror 04 §7)
│   │   ├── api/                  # routers: auth, work_orders, dispatch, reschedule, incidents, dashboard
│   │   ├── services/
│   │   │   ├── llm.py            # Anthropic wrapper: structured output, retry, validate
│   │   │   ├── maps.py           # Google Maps + Redis cache + haversine fallback
│   │   │   ├── rag.py            # ChromaDB retrieval + embeddings
│   │   │   ├── events.py         # Redis pub/sub + disruption detector worker
│   │   │   ├── correlation.py    # NOC alarm/ticket correlation (synthetic)
│   │   │   └── assignments.py    # state machine + locking
│   │   ├── agents/
│   │   │   ├── understanding.py  # Agent 1 LangGraph
│   │   │   ├── dispatch.py       # Agent 2 LangGraph
│   │   │   └── reschedule.py     # Agent 3 LangGraph
│   │   └── optimizer/
│   │       ├── constraints.py    # feasibility filter
│   │       ├── scoring.py        # sub-scores + weight profiles
│   │       └── solve.py          # Hungarian / CP-SAT
│   ├── scripts/seed.py           # seed data + ChromaDB + synthetic alarms
│   └── tests/                    # pytest (see 08)
└── frontend/
    ├── package.json
    ├── src/dispatcher/           # dashboard
    └── src/technician/           # PWA
```

---

## 2. Build phases (each ends runnable)

**Phase 0 — Foundations.** Docker Compose (Postgres, Redis, ChromaDB, backend, frontend). FastAPI `/health`. `pydantic-settings`. Alembic init. *Checkpoint: `docker compose up` serves `/health`.*

**Phase 1 — Data + seed.** ORM models, migrations, `seed.py` (technicians/customers/sites/parts/SLA/criticality + telecom skill taxonomy + ~5,000 WOs + synthetic alarms), ChromaDB load. *Checkpoint: `GET /technicians` returns roster.*

**Phase 2 — Agent 1.** `services/llm.py`, `services/rag.py`, `services/correlation.py`, `agents/understanding.py`, endpoints intake/understand/get. *Checkpoint: a German WO returns a valid Understanding contract with network-impact, root-cause list, dispatch-readiness, and confidences.*

**Phase 3 — Optimizer + Agent 2.** `optimizer/*`, `services/maps.py`, `agents/dispatch.py`, dispatch/assignment endpoints, state machine + locking. *Checkpoint: dispatch returns ranked recommendations with sub-scores (incl. criticality and tech-FTF) and a real explanation; confirm locks the slot.*

**Phase 4 — Events + Agent 3.** `services/events.py` detector, `agents/reschedule.py`, disruption/reschedule/apply endpoints. *Checkpoint: emergency injection → 2–3 distinct options → apply updates the board.*

**Phase 5 — Frontend.** Dispatcher dashboard (queue → Agent 1 console → dispatch → schedule board → reschedule options → metrics → incidents) and technician PWA (accept/decline, status, GPS) per `07`. *Checkpoint: end-to-end click-through.*

**Phase 6 — Outcomes + polish.** `POST /outcomes`, `decision_audit` on every decision, `GET /dashboard/metrics` (incl. truck-roll cost saved). *Checkpoint: the demo script in `08` runs clean.*

---

## 3. Bug-prevention rules (the "without bugs" core)

Each is a definition-of-done item with a matching guard test in `08 §3`.

1. **Time zones.** UTC everywhere (`TIMESTAMPTZ`, `datetime.now(timezone.utc)`); convert only at the UI. Technician shifts are depot-local — convert with depot tz when checking availability. *#1 source of scheduling bugs.*
2. **LLM JSON.** Never prefill `{` (Sonnet 4.6 → 400). Tool/structured output + Pydantic validate; on failure, one retry then triage. Never pass an unvalidated dict to the optimizer.
3. **Optimizer infeasibility.** Always handle empty candidates (`infeasible_reason` + triage). Never index `[0]` into an empty list.
4. **Determinism.** Fixed OR-Tools/NumPy seed; deterministic tie-break (lowest `technician_id`).
5. **Concurrency / double-booking.** Confirm acquires `lock:tech:{id}` AND relies on `uq_active_slot`. Handle the `409` race by re-dispatching.
6. **Maps quota & latency.** Cache in Redis (1h); batch pairs; haversine fallback on API error so the demo never hard-fails.
7. **Idempotency.** Honor `Idempotency-Key` on intake/assignment.
8. **State machine.** All transitions via `assignments.transition()`; illegal → `409`; never mutate `state` in a router.
9. **Confidence never null in UI.** Default missing to a low value and flag.
10. **Weights validation.** Assert each profile sums to 1.0 at load; refuse to start otherwise.
11. **Secrets.** Env only (`ANTHROPIC_API_KEY`, `GOOGLE_MAPS_API_KEY`, JWT secret); never log PII/keys.
12. **Migrations.** Schema changes via Alembic only.

---

## 4. Coding standards
- Type hints everywhere; Pydantic v2 for all I/O; `ruff` + `mypy` in CI.
- `optimizer/` and `scoring` are pure functions — no DB/LLM inside; data in, scores out. Keeps the solver deterministic and trivially testable.
- Each LangGraph node small and unit-tested with mocked I/O nodes.
- Frontend: typed API client generated from `04 §7`; never hand-duplicate shapes.

---

## 5. Definition of done (per agent)
- **Agent 1:** valid contract for all seed WOs across ≥3 languages; network-impact + root-cause + dispatch-readiness populated; compliance fields from rules; invalid extraction → triage.
- **Agent 2:** feasibility filter eliminates ineligible techs; ranked recommendation with sub-scores incl. criticality and tech-FTF; explanation reflects real numbers; assignment locks the slot.
- **Agent 3:** disruption detected → 2–3 distinct options → apply updates the board and re-notifies; audit written.
- **Correlation:** co-located/co-timed synthetic tickets + alarms group under one `parent_incident_id` and raise a major incident.
