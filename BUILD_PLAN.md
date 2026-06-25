# BUILD_PLAN.md

**The construction checklist. Eight milestones, each ends with a thing you can demo.**

This expands `01_POC_Feature_Development.md §8` (M0–M7) into the files and tasks an engineer actually does. Every milestone has: prerequisites, file list, test/verification command, and the **one** thing you should be able to show at the end. Don't move on until that thing works.

Time estimates assume one engineer building solo and a working `LOCAL_DEV_SETUP.md`. Halve them if you've done this stack before; double them if you haven't.

---

## How to use this file

1. Tick each milestone's exit criterion before starting the next.
2. The files marked **✅ built** ship in `fieldmind_poc_repo/` — you're verifying, not creating.
3. Files marked **🟡 coded** need local services to actually execute — verify by running them.
4. Files marked **🟧 to build** are the work.

---

## M0 — Data foundation (½ day)

**Prereq:** `LOCAL_DEV_SETUP.md` complete; Postgres + Redis up; venv active.

**Files:**
- ✅ `backend/app/db.py`, `backend/app/models.py`
- ✅ `backend/alembic/` (the migrations directory — generate with `alembic init alembic` if not present, then `alembic revision --autogenerate -m "initial"`)
- 🟡 `backend/scripts/seed.py`

**Tasks:**
1. `alembic upgrade head` — creates all tables.
2. `python -m scripts.seed` — populates 50 techs, 30 sites, 200 WOs, 8 alarms.
3. `psql -U fieldmind -d fieldmind -c "SELECT count(*) FROM work_orders;"` → 200.

**Exit criterion:** `GET /api/v1/technicians` (once M2 is done) returns the 50‑tech roster. For now, query the DB and see rows.

**Demo artefact:** a screenshot of `psql \dt` showing all tables + counts.

---

## M1 — Agent 1 live (1–2 days)

**Prereq:** M0 done; `ANTHROPIC_API_KEY` set OR `LLM_MODE=stub`.

**Files:**
- ✅ `backend/app/schemas.py` (the Understanding contract)
- ✅ `backend/app/agents/understanding.py`
- 🟡 `backend/app/services/llm.py` (verify the tool/structured‑output extraction; **never** prefill)
- 🟡 `backend/app/services/rag.py` (ChromaDB retrieval + embedding) — **add if missing**

**Tasks:**
1. Run the unit tests: `pytest tests/test_understanding.py -q` → all green.
2. Set `LLM_MODE=anthropic`, restart the API.
3. `POST /api/v1/work-orders` with a German LOS ticket.
4. `POST /api/v1/work-orders/{id}/understand` → returns a contract‑valid Understanding object.

**Verify:**
- `priority` is one of P1–P4 with confidence and drivers populated.
- `sla_target` came from `sla_policies` (not the LLM) — change the row in `sla_policies`, re‑run, see the new value.
- A low‑confidence input routes to `human_triage`.

**Exit criterion:** a German LOS ticket returns `routing_decision` of `auto_proceed` or `dispatcher_review` with sensible values.

**Demo artefact:** the JSON response in Swagger UI showing all fields populated with confidences.

---

## M2 — Agent 2 end to end (1 day)

**Prereq:** M1 returns valid Understanding objects.

**Files:**
- ✅ `backend/app/optimizer/constraints.py`, `scoring.py`, `solve.py` (already 23‑test verified)
- ✅ `backend/app/agents/dispatch.py`
- 🟡 `backend/app/services/maps.py` (haversine path is built; Google path is optional)
- 🟡 `backend/app/main.py` — verify the `/dispatch` and `/assignments` endpoints behave end‑to‑end against the DB

**Tasks:**
1. After `/understand`, call `POST /api/v1/work-orders/{id}/dispatch`.
2. Confirm with `POST /api/v1/assignments`.
3. Try a second `POST /api/v1/assignments` for the same `(tech, slot)` → expect 409.

**Verify:**
- The recommendation includes sub‑scores and a non‑empty `reason` (the Claude explanation).
- A non‑certified tech is never returned (feasibility filter is biting).
- Two parallel confirms on the same slot: one wins, one 409 (slot lock works).

**Exit criterion:** dispatch decision under 2 s end to end on cached ETAs; double‑book impossible.

**Demo artefact:** Swagger showing the ranked recommendation with sub‑scores and explanation, then the locked assignment.

---

## M3 — State machine + technician PWA basics (1–2 days)

**Prereq:** M2 produces assignments.

**Files:**
- ✅ `backend/app/services/assignments.py` (state machine, tested)
- ✅ `PATCH /api/v1/assignments/{aid}/status` in `main.py`
- 🟧 `frontend/src/technician/` — minimal PWA per `FRONTEND_BUILD_GUIDE.md §6`
  - `App.tsx`, `JobCard.tsx`, `StatusStepper.tsx`, `manifest.json`, service worker

**Tasks:**
1. Build the technician PWA's Accept/Decline + status stepper.
2. From the PWA, Accept an assignment → state advances `proposed → notified → accepted`.
3. Decline → `declined` row in DB **and** a `disruption_events` row.

**Verify:**
- Illegal transitions return 409 (try `proposed → completed` directly via curl).
- Decline writes a disruption event (`SELECT * FROM disruption_events;`).

**Exit criterion:** declining from the PWA visibly creates the disruption event the next milestone consumes.

**Demo artefact:** the assignment lifecycle from the dispatcher confirm through to a PWA decline, with the disruption event landing.

---

## M4 — Event substrate + Agent 3 (2 days)

**Prereq:** M3 produces disruption events.

**Files:**
- ✅ `backend/app/agents/reschedule.py`
- 🟧 `backend/app/workers/disruption_worker.py` — Redis subscriber (`EVENT_AND_CORRELATION_WORKERS.md §2`)
- 🟧 `backend/app/services/events.py` — publish helper, `publish_disruption(event)`
- 🟡 `POST /api/v1/events/disruption` and `POST /api/v1/reschedule` in `main.py`

**Tasks:**
1. Run the worker in a second process: `python -m app.workers.disruption_worker`.
2. Publish a synthetic emergency: `POST /api/v1/events/disruption` with `type: "emergency"`.
3. The worker re‑optimises the affected slice; calling `POST /api/v1/reschedule {event_id}` returns 2–3 distinct options.
4. `POST /api/v1/reschedule/{run_id}/apply {option_index: 0}` updates assignments.

**Verify:**
- Options are genuinely different (different techs moved, different travel/SLA trade‑offs).
- Applying an option re‑notifies technicians (via the PWA's polling or websocket — websocket is roadmap; polling is fine for the POC).
- The decline cascade works: PWA decline → worker fires → new option produced.

**Exit criterion:** an injected emergency yields three options on the board; applying one re‑plans and re‑notifies.

**Demo artefact:** a short screen recording of the disruption → three options → apply → board update cycle.

---

## M5 — NOC alarm correlation (1 day)

**Prereq:** M4 working; the 8 synthetic alarms from `seed.py` are in `network_alarms`.

**Files:**
- 🟧 `backend/app/workers/correlation_worker.py` — `EVENT_AND_CORRELATION_WORKERS.md §3`
- 🟧 `backend/app/services/correlation.py` — grouping algorithm (zone + time window + topology)
- 🟧 `GET /api/v1/incidents` in `main.py`

**Tasks:**
1. Run the correlation worker.
2. The seeded co‑located cluster collapses into **one** `parent_incident_id`.
3. The related P1 work order links to the parent incident.

**Verify:**
- `SELECT parent_incident_id, count(*) FROM work_orders WHERE parent_incident_id IS NOT NULL GROUP BY 1;` → one row.
- `GET /api/v1/incidents` returns the major‑incident card with `alarm_count = 6` (or whatever the seeded cluster size is).

**Exit criterion:** the alarm cluster shows as ONE incident, not many — "dispatch once, not fifty times" provable on screen.

**Demo artefact:** the Incidents view showing the parent incident with linked alarms and tickets.

---

## M6 — Frontend screens + KPI/audit views (3–5 days)

**Prereq:** all backend endpoints produce real data.

**Files (all in `frontend/src/dispatcher/`):**
- 🟧 `App.tsx` + routing (`Queue`, `Dispatch`, `Schedule`, `Metrics`, `Incidents`)
- 🟧 `pages/QueuePage.tsx` — the landing screen
- 🟧 `pages/UnderstandingConsole.tsx` — Agent 1 review
- 🟧 `pages/DispatchConsole.tsx` — Agent 2 ranked picks
- 🟧 `pages/ScheduleBoard.tsx` — Agent 3 reschedule options
- 🟧 `pages/IncidentsPage.tsx` — major‑incident view
- 🟧 `pages/MetricsPage.tsx` — KPIs + truck‑roll cost saved + audit list
- 🟧 `components/` — `ConfidenceChip`, `PriorityPill`, `SLATimer`, `ScoreBar`, `RoutingBadge`
- 🟧 `lib/api.ts` — typed client generated from the OpenAPI schema

Detail in `FRONTEND_BUILD_GUIDE.md`.

**Tasks:**
1. Wire each screen to its endpoint; do them in this order: Queue → Understanding → Dispatch → Schedule → Incidents → Metrics.
2. After each screen works, run the chunk of the demo script that touches it.

**Exit criterion:** the Fiber Outage Day script from `01_POC_Feature_Development.md §2` runs through the UI end to end.

**Demo artefact:** screenshots of all 6 dispatcher screens + the technician PWA.

---

## M7 — Demo hardening + testing (1–2 days)

**Prereq:** M0–M6 complete.

**Files:**
- 🟧 `backend/tests/integration/` — see `TESTING_GUIDE.md §3`
- 🟧 `backend/tests/bug_guards/` — see `TESTING_GUIDE.md §4`
- 🟧 `backend/tests/test_demo_determinism.py` — fixed‑seed assertion that the demo run produces the same assignments every time
- 🟧 `DEMO_RUNBOOK.md` (separate file in this package)

**Tasks:**
1. Cache the live‑demo LLM responses (`backend/app/services/llm_cache.py`) so demo calls are instant and identical.
2. Verify haversine fallback works with `USE_GOOGLE_MAPS=false`.
3. Run `pytest tests/` end to end (target: all green).
4. Do **two clean demo runs** from `fm-reset` → `Fiber Outage Day` to make sure nothing depends on stale state.

**Exit criterion:** two consecutive clean runs of the demo script complete without intervention.

**Demo artefact:** a recorded end‑to‑end run, ~12 minutes.

---

## Dependency graph

```
M0 ──► M1 ──► M2 ──► M3 ──► M4 ──► M5
                     │              │
                     └──► M6 ◄──────┘
                              │
                              ▼
                              M7
```

M3 and M4 can run partly in parallel with M6 once the contracts are stable.

---

## What to do when something breaks

- **Test regression:** the 32 unit tests are the canary. If they break after a change, you've moved decision logic into a place that shouldn't have it (e.g. the LLM is computing a score). Revert and re‑think.
- **A milestone takes 2x its estimate:** drop scope before adding time. Check the 🟧 list — there's almost always a "✅ enough for demo" subset.
- **The demo flow doesn't work end to end after M6:** stop adding features; run M7 immediately. Demo hardening is what makes the build look finished.

When all eight tick, you have the application built end to end.
