# FieldMind AI — Proof of Concept Package

**Prepared by:** Motiveminds Consulting Pvt. Ltd.
**Solution:** FieldMind AI · **Version:** Proof of Concept
**Audience:** delivery, technical evaluation, and the teams who will run the demo

This document is the practical companion to the Concept and Architecture documents. It states what
has actually been built, how to run it, how to demonstrate it, what has been verified, and where the
honest boundaries of the proof of concept sit.

---

## 1. What is built

Every capability in both proposals that is marked "built" is genuinely working in this codebase, end
to end, for both clients.

| Capability | Maps to | Status |
|---|---|---|
| AI work-order understanding (Agent 1) | Vena §10 · Alghanim Challenge 1 | ✅ Built and verified |
| Intelligent dispatch (Agent 2) | Vena §13 · Alghanim Challenge 2 | ✅ Built and verified |
| Dynamic rescheduling (Agent 3) + auto-reassign | Vena §13 · Alghanim Challenge 3 | ✅ Built and verified |
| Alarm / ticket correlation | Vena §11 | ✅ Built and verified |
| Dispatcher console | both | ✅ Built and verified |
| Technician mobile interface (PWA) | both | ✅ Built and verified |
| Executive dashboard + decision audit trail | Vena §15 · Alghanim Challenge 4 | ✅ Built and verified |
| Domain packs (renewable / facilities / telecom) + live switch | both | ✅ Built and verified |
| Predictive maintenance | Vena §12 | 🟡 Future phase |
| Seasonal / surge capacity planning | Alghanim Challenge 5 | 🟡 Future phase |

---

## 2. What's in the package

The proof of concept is a complete, runnable stack: a FastAPI backend carrying the three agents, the
optimiser, the workers and the Alembic migrations; a React progressive web app serving both the
dispatcher console and the technician interface; PostgreSQL and Redis; the three domain packs; and a
reproducible synthetic-world generator. Continuous integration runs the backend tests, the
migration-drift guard, the frontend build and an end-to-end smoke test on every change.

The synthetic world matters for a clean demonstration: a fixed seed regenerates the same plants,
buildings, technicians and work orders every time, so the hero scenarios — the Vena inverter
shutdown and the Al Razi Hospital cooling failure — are always present and always read the same way.

---

## 3. Running it

The whole stack comes up with one command, after which the world is generated:

```powershell
docker compose --profile app up -d --build
docker compose --profile app exec api python -m scripts.seed
```

Then the dispatcher console is at `http://localhost:5173` (sign in as
`demo@fieldmind.local` / `demo`), the technician interface at `http://localhost:5173/t`, and the API
with its Swagger documentation at `http://localhost:8080/docs`.

Switching between clients is either a single dropdown in the dispatcher console — it re-seeds the
chosen client's world in a few seconds — or a deploy-time setting (`DOMAIN: renewable | facilities |
telecom`) for a dedicated per-client instance. In a real engagement each client gets their own
instance; the in-app switch exists so one screen can show both during an internal or capability
review.

---

## 4. The demonstration

The same six screens tell the story for either client. Scope the queue to a single plant or building
using the filter, then walk the loop.

The **queue** shows work that has already been understood, prioritised and routed, each row with an
SLA timer. Opening the hero P1 reveals **Agent 1's** structured understanding — asset, priority with
its drivers, the SLA pulled from the policy table, the required skills and parts, the business
impact, and a dispatch-readiness score. Confirming moves to the **dispatch console**, where **Agent
2** shows how many technicians were eliminated by the hard feasibility filter and ranks the rest with
visible sub-scores and a plain-English reason; the Balanced, SLA-first and Travel-first tabs change
the weighting and the score in front of the audience. Locking the slot puts the job on the
**schedule board** and into the **technician interface**, where the engineer accepts and advances the
status, or declines — at which point the job **auto-reassigns** to the next-best engineer with no
dispatcher action. The **schedule board's** emergency injection demonstrates **Agent 3**: it
re-plans the affected plant and offers ranked trade-offs, and applying one books the work live so the
emergency appears on the board. The **incidents** screen shows an alarm storm collapsing into a
single correlated incident, and the **metrics** screen closes on the before/after KPIs and the
decision audit trail.

The two hero scenarios:

- **Vena:** an inverter high-temperature shutdown becomes a P1 work order requiring inverter
  certification and grid-tie skills, with generation at risk flagged, dispatched to the nearest
  certified engineer.
- **Alghanim:** "AC not cooling in Ward 3" at Al Razi Hospital becomes a P1 requiring HVAC and
  chiller certification, on a hospital-tier fifteen-minute response SLA, with occupants and
  life-safety as the impact.

---

## 5. What has been verified

The backend carries 57 unit and bug-guard tests and 5 integration tests against a real PostgreSQL,
all passing. The migration-drift guard is clean, so the schema and the migrations are in lockstep.
The frontend builds under strict type checking. After every change to a domain pack we re-run the
telecom baseline to confirm the change is behaviour-preserving, and the end-to-end loop —
queue through understanding, dispatch, decline-and-reassign, incidents and metrics — has been
verified live for both the renewable and facilities clients.

---

## 6. The numbers, and how they are produced

The metrics dashboard reports, on roughly 145 completed outcomes:

| KPI | Before → After | How produced |
|---|---|---|
| SLA compliance | 82% → 97% | measured from outcomes |
| First-time fix | 78% → 90% | measured from outcomes |
| Dispatch time | 15 min → 28 s | illustrative |
| Workforce utilisation | 58% → 79% | illustrative |
| Travel index | 1.00 → 0.82 | illustrative |
| Manual effort | 1.00 → 0.25 | illustrative |

SLA compliance and first-time-fix are measured from the recorded outcomes; the rest are illustrative
baselines pending live data. We are deliberate about not presenting these as the client's numbers —
the pilot measures them on the client's own operations against the client's own baseline.

Cost avoidance is computed by a transparent method rather than a single headline figure, and
expressed in the client's currency — for renewable, minutes of asset downtime avoided multiplied by
tariff or availability value; for facilities, after-hours callouts and repeat visits avoided
multiplied by the client's rate, plus SLA penalties avoided. The running demo currently shows this in
euros as a placeholder; for a client presentation it is a single configuration change to rupees or
Kuwaiti dinar.

---

## 7. Scope and honest boundaries

In scope for the proof of concept is the full understand-dispatch-reschedule loop, correlation, the
dashboards and audit trail, the technician interface, and the three domain packs — all runnable
offline and reproducibly.

Out of scope, and explicitly flagged as future phases, are predictive maintenance, seasonal capacity
planning, live SCADA/EAM/CAFM connectors, push notifications, and production-grade datastores and
event bus. Three components in the running system are intentionally POC-grade with an already-designed
upgrade: understanding (keyword rules today, the production LLM path already implemented), maps
(straight-line distance today, drive-time routing in production), and the event bus and vector store
(lightweight today, managed services in production).

One point worth stating plainly to a technical reviewer: in the proof of concept FieldMind holds its
own seeded operational store so it can run without a live integration. In production it is the
decision layer — it reads from and writes back to your systems of record rather than becoming the
master of your data.

Standing up a production deployment additionally requires the client's cloud environment, managed
datastores, a security review, integration credentials, and real customer-data handling under the
applicable data-protection regime.

---

## 8. How it answers each proposal

For Vena, the POC delivers everything listed in the proposal's deliverables: the renewable data
model, a sample SCADA alarm dataset, AI understanding, the intelligent dispatch engine, the dynamic
rescheduling engine, the technician mobile interface, the dispatcher and executive dashboards, the
demonstration, and the technical documentation. The §11 priority-and-correlation behaviour and the
§13 case study (the long-travel inverter scenario) are both demonstrated; predictive maintenance
(§12) is the future phase.

For Alghanim, challenges one through four — manual prioritisation, manual assignment, dynamic
schedule changes, and limited visibility — are all built. Challenge five, the peak summer HVAC
surge, is handled today through instant prioritisation and dispatch and is the natural home for the
predictive capacity-planning phase.

---

## 9. From here

The recommended next step is a six-to-eight-week pilot on one plant for Vena or one building
portfolio for Alghanim: connect a live feed, switch on the production understanding and routing,
measure the before-and-after on real data, and roll the mobile interface out to a small crew. That is
followed by multi-site production rollout with deep EAM/CMMS integration, a durable event bus and
managed datastores, executive analytics, and operational handover — and, beyond that, the predictive
and seasonal-capacity capabilities.
