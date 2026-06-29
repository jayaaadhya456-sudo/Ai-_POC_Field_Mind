# FieldMind AI — Architecture Document

**Prepared by:** Motiveminds Consulting Pvt. Ltd.
**Solution:** FieldMind AI · **Version:** Proof of Concept
**Audience:** CTO, solution architects, platform and integration engineers

This document describes how FieldMind is built today, the reasoning behind the structure, and the
path from the proof of concept to a production deployment. It is the technical companion to the
Concept Document; where the two overlap, this one is the source of truth on *how*.

---

## 1. What the architecture is trying to achieve

Four constraints shaped every decision in the codebase.

It has to **augment the systems you already run**, not replace them. The renewable business already
has SCADA and asset-performance platforms; the facilities business already has CAFM, BMS and a
helpdesk. FieldMind is the layer that makes the dispatch and reschedule calls those systems leave to
a person, and writes the reasoning back.

It has to be **explainable and auditable**, because the decisions carry contractual and, in
facilities, life-safety weight. So the parts that must be reliable are deterministic, and the
language model is kept out of the decision path.

It has to serve **more than one industry from one codebase**, because maintaining a separate fork
per client is how a product dies. That requirement produced the domain-pack mechanism described in
section 6.

And it has to be **safe to demonstrate** — offline, reproducible, and fully tested — while leaving a
clean, already-designed path to production for the few components that are deliberately POC-grade.

---

## 2. System shape

```mermaid
flowchart LR
  subgraph Sources["Intake (per domain)"]
    SCADA[SCADA / asset-performance]
    CAFM[CAFM / Helpdesk / BMS]
    CALL[Phone / Email / Mobile]
  end

  subgraph API["FastAPI backend"]
    A1[Agent 1: Understanding]
    A2[Agent 2: Dispatch]
    A3[Agent 3: Reschedule]
    OPT[Optimiser: feasibility + scoring]
    SM[Assignment state machine]
    CFG[Domain-pack registry]
  end

  subgraph Workers
    CW[Correlation worker]
    DW[Disruption worker]
    ST[SLA timer scan]
  end

  DB[(PostgreSQL)]
  RZ[(Redis: events + slot locks)]
  FE[React PWA: dispatcher + technician]

  Sources --> API
  A1 --> A2 --> SM
  A3 --> SM
  A2 --> OPT
  A3 --> OPT
  API <--> DB
  API <--> RZ
  Workers <--> RZ
  Workers <--> DB
  FE <--> API
  CFG -. selects vocabulary / rules / branding .-> API
```

The important property of this picture is that everything inside the API box is **domain-neutral**.
The optimiser, the agents, the state machine, the correlation engine and the API contract know
nothing about solar inverters or hospital chillers. All of that lives in a domain pack that the
registry selects at runtime.

---

## 3. The backend

The backend is a FastAPI application in Python. It is organised so that the pure decision logic never
touches the database or the network directly — that separation is what makes the optimiser unit-
testable and deterministic.

The **agents** (`app/agents/`) orchestrate the three decisions: `understanding.py`, `dispatch.py`
and `reschedule.py`. They are thin; the real work is delegated.

The **optimiser** (`app/optimizer/`) is the heart of the product. `constraints.py` holds the hard
feasibility rules; `scoring.py` holds the six normalised objectives and the weight profiles, with a
guard that refuses to load a profile whose weights do not sum to one; `solve.py` ranks candidates and
derives the margin-based confidence. These are pure functions over plain dictionaries.

The **services** (`app/services/`) wire the engine to the outside world: `llm.py` (the only place a
language model is called, with stub, Claude and Ollama backends), `correlation.py` (incident
clustering), `assignments.py` (the state machine, the Redis slot lock, the shared
create-assignment routine and the next-technician selector used by auto-reassign), `maps.py` (ETA,
straight-line today with a routed path designed for production), and `events.py` (publishing to the
event bus).

The **domain packs** (`app/domains/`) are described in section 6.

`main.py` exposes the REST API; `repo.py` translates ORM rows into the dictionaries the optimiser
consumes; `models.py` is the ORM; `schemas.py` holds the Pydantic contracts that the optimiser and
the frontend agree on; `auth.py` handles JWT and role-based access; `middleware.py` adds structured
logging, the error envelope, security headers and optional rate limiting. Alembic owns the schema,
and continuous integration fails the build on any drift between the models and the migrations.

Three background **workers** run alongside the API: one clusters alarms and tickets into incidents,
one consumes disruption events for the rescheduling analytics, and one scans for SLA-at-risk
assignments.

---

## 4. The data model

All durable data lives in PostgreSQL across fifteen tables, grouped as reference data
(`skills`, `parts_catalog`, `sla_policies`, `criticality_weights`), the world (`customers`, `sites`,
`technicians`, `technician_skills`, `van_inventory`), the operational records (`work_orders`,
`assignments`, `outcomes`, `network_alarms`), the AI and audit records (`disruption_events`,
`reschedule_runs`, `decision_audit`), and authentication (`users`).

Two tables carry most of the weight. A `work_order` holds the raw intake text, its status, and the
Agent 1 output as a JSON document (`understanding`) alongside the overall confidence, the routing
decision, and a parent-incident link set by correlation. An `assignment` holds the state-machine
state — proposed, notified, accepted, en route, on site, completed, or one of the terminal states
declined / no-ack / cancelled — together with the schedule window, the dispatch score, the ETA and
the reason. A partial unique index on technician plus start time, combined with a short-lived Redis
lock, prevents two jobs being booked into the same slot.

The single most useful property of this model for the multi-industry goal is that it is **generic**.
Nothing in the schema is renewable-specific or facilities-specific; only the *contents* and the
*labels* differ between domains. Adding an industry therefore needs no migration.

---

## 5. How each decision is actually computed

This is the section a CTO should press on, because it is where the "the model narrates, the optimiser
decides" claim is either true or it is not.

**Agent 1 — Understanding.** The flow is: detect language, extract structure, reconcile against
rules, compute impact and readiness, score confidence, route. The extraction step is the only one
that is a language task. In the POC it is a deterministic keyword rule-runner driven by the active
domain pack; in production it is Claude, called through tool-use, with the code path already
implemented. Everything after extraction is deterministic and owns the values that matter: the **SLA
target is looked up from the policy table** (tier and priority, scaled by criticality), never
produced by the model; the **overall confidence** is the minimum of the issue, priority and skill
confidences, so the work order is only as trusted as its weakest critical field; **routing** applies
fixed thresholds (auto at or above 0.90, review at or above 0.70, otherwise human triage), and any
readiness blocker forces at least a review.

**Agent 2 — Dispatch.** First the hard feasibility filter eliminates any technician who lacks a
required certification, is in the wrong zone, is off shift, or is not carrying the primary part.
Eligibility is a gate, not a score — you cannot out-score a missing certification. The survivors are
then scored on six objectives, each normalised to a zero-to-one scale and combined with the active
weight profile. Under the Balanced profile the weights are travel/ETA 0.28, SLA-risk margin 0.24,
asset criticality 0.16, workload balance 0.14, first-time-fix 0.13 and skill proficiency 0.05; the
SLA-first and Travel-first profiles simply shift weight onto SLA or travel. The "why this pick"
sentence is generated from the real scores — by a rule in the POC, by the LLM in production.

**Agent 3 — Reschedule.** When an emergency, decline or delay disrupts the plan, the engine
re-optimises only the affected slice of the schedule under the three profiles, removes duplicate
plans, and returns one to three ranked trade-off options: how many assignments change, how much
travel is saved, the SLA outcome (on-time, at-risk, breach), a confidence figure, and a reason.
Applying an option books the affected work orders to their best-fit engineers, which is what makes an
injected emergency actually appear on the schedule board. A separate, faster path handles a
technician decline: it auto-reassigns the job to the next-best eligible engineer inline, with no
dispatcher action, bounded by a configuration flag so the behaviour is something you switch on
deliberately.

**Correlation.** Alarms and tickets belong to the same incident when they share a zone and fall
within a five-minute window — a deliberate topology proxy for the POC. A cluster becomes a major
incident at five or more alarms, or three or more linked tickets. In production the zone proxy is
replaced by your real network or asset topology, so correlation follows actual electrical and
physical dependency.

---

## 6. The domain-pack mechanism

A domain pack is a single object (`app/domains/base.py`) that carries everything industry-specific:
branding and labels, the skills and parts catalogues, customer and site naming, the tier and
criticality weights, the SLA matrix, the zones, the asset types, the sample intake texts, the
channels, the technician mix, the keyword extraction rules, the impact model, an address generator,
and the demo scenarios. Three packs exist today — renewable, facilities and telecom — and
`get_domain()` returns the active one based on the `DOMAIN` setting, with a runtime override that
powers the in-app client switcher.

A handful of seams read the active pack rather than hard-coding anything: the seed generator, the
extraction rule-runner, the repository helpers that map skills to categories and supply criticality
weights, the demo injectors, and the configuration endpoint that drives the frontend's branding,
labels and zone list. The impact model is deliberately domain-neutral in shape — each pack's impact
function emits a headline, a severity, and a list of label/value factors, stored in the work order's
JSON understanding and rendered generically by the UI. For renewable that reads as generation at
risk, grid-export status and revenue risk; for facilities as occupants affected, life-safety and
building tier.

Adding an industry is therefore configuration: write `app/domains/<name>.py`, register it, set the
`DOMAIN`, and re-seed. No engine, schema or UI code changes.

---

## 7. Cross-cutting concerns

Access is controlled by bcrypt-hashed users and signed JWTs, with three roles — dispatcher,
technician and admin. A demo mode enables the demo logins and the demo controllers used in a
presentation.

Observability comes from structured JSON request logging with a per-request identifier, a consistent
error envelope, and liveness and readiness probes. Security covers environment-driven CORS lockdown,
security headers, and optional per-IP rate limiting. A fixed optimiser seed and an on-disk LLM
response cache make demonstrations reproducible.

The compliance story rests on the decision audit log: every agent decision is written with its
inputs, scores, chosen action, the actor, and a timestamp. Combined with deterministic decisioning
and the confidence-threshold routing, this is the human-oversight evidence base that the EU AI Act's
expectations are used as a design reference for, and that maps onto the regimes governing each
deployment (India's DPDP Act and the CEA framework for the renewable deployment; Kuwait's data-
protection and health-data norms for facilities).

---

## 8. From POC to production

We are explicit about what is production-grade today and what is intentionally POC-grade. The
decision engine, the state machine, the SLA policy lookup, the optimiser and the audit log are
production-grade now and do not change. Three things are stand-ins with an already-designed upgrade:

| Area | Today (POC) | Production |
|---|---|---|
| Understanding | deterministic keyword rules | Claude via tool-use (path implemented) + retrieval over your history |
| Maps / ETA | straight-line (haversine) distance | drive-time routing with live traffic |
| Event bus / vector store | Redis pub-sub / lightweight store | durable managed bus (Service Bus or Kafka) / managed vector store |
| Intake | seeded data + demo injectors | live SCADA / EAM / CAFM connectors |
| Impact telemetry | heuristic from site magnitude | live kW from SCADA, occupancy from BMS |
| Notifications | in-app polling | push / websockets |
| KPI baselines | measured outcomes + illustrative baselines | measured on your data against your baseline |

One honesty point worth stating to the reviewer plainly: in the POC, FieldMind persists its own
seeded operational store so it can run offline. That is what lets the demo work without a live
integration. In production it is the decision layer — it reads from and writes back to your systems
of record rather than becoming the master copy of your data.

---

## 9. Deployment

The backend and frontend each ship as a container. A single Docker Compose profile brings up
PostgreSQL, Redis, the API (which applies the Alembic migrations on start), the workers, and the
nginx-served single-page app. Configuration is entirely environment-driven — the active domain, the
LLM mode, the database and Redis URLs, CORS origins, the JWT secret, rate limiting, and the
auto-reassign flag. The target production environment is any container platform with managed
PostgreSQL and Redis, a durable event bus, and the client's SCADA, EAM or CAFM integrations.

Onboarding a new portfolio is a matter of importing the reference data — skills and certifications,
the parts catalogue, the SLA policy matrix, the technician roster and van inventory — and pointing
the intake at the client's event source.

---

## 10. Verification

The POC is covered by 57 backend unit and bug-guard tests and 5 integration tests against a real
PostgreSQL, with the migration-drift guard and a strict frontend build in continuous integration.
After every change to a domain pack, the telecom baseline is re-run to confirm the refactor is
behaviour-preserving. The fixed seed means the same world — including the hero work orders for each
client — regenerates identically on every run, which is what makes the demonstration reliable.
