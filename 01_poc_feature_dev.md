# 01 — POC Feature Development

**Field Service Optimization & AI Dispatch (Telecom) — "FieldMind"**
Detailed feature‑development document for a single, locally‑runnable proof of concept.

---

## 1. Purpose & how to read this

This document defines **one** POC — not a menu of options — that demonstrates the complete value thesis of the source material: turning messy telecom work orders into structured, costed work items; assigning them optimally; and re‑optimizing the day when reality breaks the plan. It tells you exactly **what to build**, **what data it runs on**, and **how to run it on a 16 GB Apple‑Silicon Mac**.

Doc 02 covers the architecture (POC vs production). Doc 03 gives you the Mermaid diagrams.

A note on honesty: this is a **specification + plan**, written on top of an already‑implemented decision core (the optimizer, the contracts, the state machine — built and unit‑tested with 32 passing tests in the prior build package). Where something is built vs merely specified, §3 and §4 say so plainly.

---

## 2. The single POC use case — "Fiber Outage Day"

A telecom operator running fiber (FTTH/GPON), enterprise circuits (MPLS/SD‑WAN), and mobile sites (4G/5G towers) across one metropolitan region. The POC plays out **one working day** as a continuous narrative, and that narrative is deliberately constructed so it touches every feature exactly once.

**The story the demo tells:**

1. **Morning intake.** A batch of work orders arrives across channels (web form, IVR transcript, email, chatbot log, NOC alarm) in mixed languages (German / French / English) and mixed quality — symptom descriptions, missing addresses, customers who mark everything "urgent."
2. **Understanding (Agent 1).** Each order is read by Claude and turned into a structured, confidence‑scored work item: issue type on a telecom taxonomy, ranked probable causes, priority with drivers, SLA target, required skills, estimated duration, recommended parts, network impact, and a routing decision — *auto‑proceed*, *dispatcher review*, or *human triage*.
3. **Triage at the queue.** The dispatcher sees the queue, trusts the green (high‑confidence) items, and eyeballs the amber ones. They open a flagged order, confirm or correct it.
4. **Dispatch (Agent 2).** On confirm, the deterministic engine filters 11 technicians down to the 4 who are actually *eligible* (certified, in‑zone, on‑shift, parts available), scores the survivors on travel/ETA, SLA‑risk, network criticality, workload, and technology‑specific first‑time‑fix, and ranks them. Claude narrates *why* the top pick won, grounded in the real scores. The dispatcher confirms; the technician's slot is locked.
5. **The field responds.** On the technician PWA, the assignee accepts (or declines). Accept advances the state machine; decline fires a disruption event.
6. **Midday emergency + mass‑outage detection.** A P1 fiber cut lands. **NOC alarm correlation** notices 6 alarms from co‑located equipment within a short window, fuses them into **one parent incident**, and flags a *major incident* instead of opening 6 tickets.
7. **Reschedule (Agent 3).** The emergency forces a re‑plan. The same optimizer re‑runs over just the affected slice under three weight profiles and returns **three trade‑off options** — *minimize SLA risk* (recommended), *minimize travel*, *balanced* — each narrated by Claude. The dispatcher picks one; the board updates.
8. **A decline cascades.** A technician declines a reassigned job → Agent 3 fires again and auto‑reassigns. This shows the loop closing.
9. **End of day.** The metrics view shows before/after KPIs (SLA compliance, utilization, first‑time‑fix, dispatch time, travel index), the headline **truck‑roll cost saved**, and a decision **audit trail** where every assignment logs its inputs, scores, and the operator's action.

**Why one use case and not five agents:** the source review correctly concluded that a flawless three‑agent run beats a shaky five‑agent one. Predictive maintenance, multi‑crew dispatch, weather intelligence, and an executive copilot are **named roadmap**, not POC scope (see Doc 02 §8 and the deferred‑scope rationale). The POC's job is to prove the core loop end to end, on synthetic data, on your laptop.

---

## 3. Coverage check — does the source cover all the points?

Every requirement extracted from the source (the original Sections 1–4 brief plus the agent expansions) is listed below with an honest build status.

**Status legend:** ✅ built & tested · 🟡 coded, needs local infra/key to run · 🟧 specified, not yet built · 📝 compressed in source, needs write‑up.

### 3.1 Business & research content (original Sections 1–3)

| Point | Status | Note |
|---|---|---|
| FSM definition | 📝 | Treated as orientation only in source; write up if needed for the deck. |
| Telecom industry challenges | 📝 | Same. |
| Why traditional dispatch fails | 📝 | Argued inside the agent reviews; not a standalone section. |
| Current dispatcher workflow (AS‑IS) | 📝 | Needs the per‑step breakdown (activities/inputs/outputs/pain/risk/cost). |
| Current scheduling process | 📝 | Same. |
| Operational bottlenecks | 📝 | Same. |
| SLA challenges | ✅/📝 | Modeled in the design (SLA clock, breach prediction); narrative section optional. |
| Technician utilization | ✅/📝 | Modeled (utilization KPI, workload balancing); narrative optional. |
| Customer experience | 📝 | Touched; not written up. |
| Cost drivers | ✅ | Truck‑roll economics researched and used as the headline KPI. |
| Real‑world examples (vendors/operators) | 📝 | Vendors named (Salesforce Field Service, SAP FSM, IFS, ServiceMax); needs a short researched narrative. |
| AS‑IS detailed process | 📝 | Compressed; write up if required. |
| TO‑BE detailed process | 🟡/📝 | Encoded in the agent flows; narrative section optional. |

### 3.2 Agent 1 — Work Order Understanding

| Point | Status | Note |
|---|---|---|
| Business problem (poor/incomplete/unstructured tickets) | ✅ | Designed, telecom‑specific. |
| Why AI vs manual/rules | ✅ | Documented (asymmetry, multilingual, volume). |
| Read text → issue type, priority, urgency, skills, effort, parts | ✅ | Full extraction contract defined. |
| Input examples | 🟡 | Defined; live examples come from the seed (§5). |
| Output (issue, priority, skills, duration, confidence) | ✅ | JSON contract fixed (interface to Agent 2). |
| AI architecture (LLM, prompt eng, classification, confidence) | ✅ | 5‑layer design; LLM via structured outputs. |
| Operator screen | 🟧 | Wireframe + UI/UX spec exist; screen not yet coded. |
| Live LLM orchestration | 🟡 | Coded (LangGraph); needs an API key to run. |

### 3.3 Agent 2 — Intelligent Dispatch

| Point | Status | Note |
|---|---|---|
| Hard‑constraint feasibility filter (cert/zone/shift/parts) | ✅ | Built & tested. |
| Soft‑objective scoring (travel, SLA‑risk, criticality, load, FTF, proficiency) | ✅ | Built & tested; weights sum‑to‑1 guarded by a test. |
| Solver ranking (Hungarian for 1:1) | ✅ | Built & tested (determinism test included). |
| Margin‑based confidence | ✅ | Defined (top vs runner‑up margin + input completeness). |
| Claude explanation grounded in real scores | 🟡 | Coded; needs a key to generate live. |
| Dispatch console screen | 🟧 | Specified; not coded. |

### 3.4 Agent 3 — Dynamic Rescheduling

| Point | Status | Note |
|---|---|---|
| Disruption detection (emergency/delay/absence/overrun/cancel/decline/traffic) | 🟡 | Logic designed; event worker needs wiring + local infra. |
| Re‑optimization via the shared engine | ✅ | Built (same optimizer, different weight profile). |
| 2–3 Pareto options narrated by Claude | ✅/🟡 | Option generation built; narration needs a key. |
| Reschedule board screen | 🟧 | Specified; not coded. |
| Real‑time substrate (GPS, SLA timers) | 🟧 | Redis pub/sub designed for POC; worker not yet built. |

### 3.5 NOC alarm correlation

| Point | Status | Note |
|---|---|---|
| Correlate ticket + alarm + geography → parent incident | 🟧 | Logic specified; correlation worker to be built. |
| Mass‑outage / major‑incident flag | 🟧 | Specified; synthetic alarm cluster designed in the seed. |

### 3.6 Cross‑cutting

| Point | Status | Note |
|---|---|---|
| Inter‑agent contracts (Pydantic) | ✅ | Built & tested. |
| Assignment state machine | ✅ | Logic built (proposed → … → completed, decline → reassign). |
| Feedback / outcomes loop data model | ✅ | Entities defined (FTF, actual vs estimated duration, SLA met, rating). |
| KPIs + truck‑roll cost saved | ✅ | Formulas defined. |
| Decision audit log | ✅ | Schema defined; written on every agent action. |
| EU compliance (GDPR / AI Act / works‑council) | ✅ | Design notes; human‑override path prominent. |
| Auth / RBAC | 🟡 | JWT + roles designed; minimal for POC. |
| PostgreSQL data model | ✅/🟡 | DDL designed; ORM coded. |
| Synthetic seed | 🟡 | Coded; needs a local DB to load. |
| 7 UI screens | 🟧 | UI/UX spec complete; frontend not built. |
| Decision‑core unit tests | ✅ | 32 passing. |
| End‑to‑end / integration tests | 🟧 | Not run; need local Postgres/Redis + key. |
| Docker Compose / runbook | ✅ | Provided in the prior package. |

**Bottom line:** the design is complete; the *brain* (optimizer, contracts, state machine) is built and tested; the *body* (UI, event/correlation workers, live wiring) is specified and partially coded. The four 📝 items are business‑narrative sections that the source compressed — optional for the POC build, useful for the client deck.

---

## 4. Feature inventory (build spec)

Grouped by component. Each lists what it does and an **acceptance criterion** you can demo against.

### 4.1 Platform‑wide

- **Multi‑channel intake** — accept work orders tagged `web_form | ivr | email | chatbot | noc_alarm`, normalized to one schema. *Accept:* a single seed produces orders on all five channels and they all land in the queue.
- **Idempotent intake & assignment** — re‑posting the same order or assignment does not duplicate. *Accept:* posting the same `work_order_id` twice yields one row.
- **UTC everywhere** — all timestamps stored and computed in UTC; the UI localizes for display only. *Accept:* a guard test rejects naive/non‑UTC datetimes.
- **JWT role‑based access** — roles `dispatcher | technician | admin`. *Accept:* a technician token cannot hit dispatcher‑only endpoints.
- **Decision audit log** — every agent decision writes inputs, candidate scores, the chosen option, and the human action. *Accept:* the metrics view replays any assignment's full decision trail.
- **Outcomes capture** — on job completion, record first‑time‑fix (y/n), actual vs estimated duration, SLA met, customer rating. *Accept:* completing a job in the PWA writes an outcome row.
- **KPI dashboard** — before/after SLA compliance, utilization, FTF, dispatch time, travel index, and truck‑roll cost saved. *Accept:* the view renders from real seeded + demo‑run data.

### 4.2 Agent 1 — Work Order Understanding (Claude)

Extracts, per field with a confidence score: **issue type** (telecom taxonomy id), **ranked probable causes**, **priority P1–P4 with drivers**, **SLA target** (rule‑derived), **required skills/certs**, **estimated duration** (with range), **recommended parts** (validated against catalog), **repeat‑failure probability**, **network impact** (customers affected, enterprise customers, tower‑backhaul flag, revenue risk), **dispatch‑readiness score with blockers**, and a **routing decision** (auto / review / triage). Multilingual (DE/FR/EN). RAG‑grounded over historically resolved tickets, the fault KB, the parts catalog, and the skills taxonomy.

*Accept:* a German symptom ticket ("rotes LOS‑Licht, kein Internet") returns issue type `CONN.OPT.LOS`, P1 with drivers, FTTH/OTDR skills, an ONT/patch‑cord parts suggestion, and `routing_decision: dispatcher_review` when any field is mid‑confidence.

### 4.3 Agent 2 — Intelligent Dispatch (deterministic + Claude narration)

**Feasibility filter first** (certified skill, service zone, on shift, parts available or collectable) → **score the survivors** on travel/ETA, SLA‑risk margin, network criticality (Hospital > Bank > Gov > Enterprise > Premium > Residential), workload balance, technology‑specific FTF, and skill proficiency → **rank with a solver** (Hungarian for 1:1) → **margin‑based confidence** → **Claude explanation** grounded in the computed scores → **dispatcher confirm/override** (override captured as training signal) → **slot lock** against double‑booking.

*Accept:* given a fiber job, the console shows "4 of 11 eligible," a ranked list with real sub‑scores, a plain‑language reason for the top pick, and confirming locks that technician's time so a second dispatch can't double‑book them.

### 4.4 Agent 3 — Dynamic Rescheduling (event‑driven + deterministic)

**Disruption detection** (emergency, delay, technician absence, job overrun, customer cancel, technician decline, traffic) from GPS/SLA‑timer monitoring → **predictive SLA‑breach surfacing** → **re‑optimize the affected slice** (not the whole board, for the POC) → **2–3 Pareto options** (min SLA risk / min travel / balanced), each narrated → **apply and re‑notify**.

*Accept:* injecting the midday P1 produces three genuinely different options (different techs moved, different trade‑offs), with one flagged recommended; applying it updates the board and re‑notifies affected technicians.

### 4.5 NOC alarm correlation

Fuse incoming **alarms + the work‑order signal + geography/topology** → assign a `parent_incident_id` to co‑located alarms within a time window → raise a **major‑incident** flag and create one incident rather than many tickets.

*Accept:* the seeded cluster of 6 co‑located alarms collapses into one parent incident shown as "major incident detected," and the related P1 work order is linked to it.

### 4.6 Technician PWA

Installable mobile web app: **accept/decline** a proposed job, advance **status** (en route → on site → completed), send **GPS**, and complete with the **outcome capture** fields. A decline emits a disruption event to Agent 3.

*Accept:* declining a job on the PWA visibly triggers an Agent 3 reschedule for that job.

---

## 5. Synthetic data plan (everything generated on your laptop)

No external data, no PII, no scraping — a single `seed.py` (Python + Faker) generates a self‑consistent world. Volumes are sized so the database is trivial and the **only** thing you meter is live LLM calls.

### 5.1 Entities & volumes

| Entity | Volume | Notes |
|---|---|---|
| Service region | 1 | One metro, divided into 4–6 service zones. |
| Sites / equipment nodes | ~40 | Each with geo‑coords, downstream customer count, backhaul flag, equipment type (ONT/OLT/MPLS PE/tower). |
| Technicians | ~50 | Telecom skill spreads, certifications, home base, shift pattern, per‑technology FTF history, current load. |
| Skills taxonomy | ~15 | FTTH, GPON, OTDR, splicing, MPLS, SD‑WAN, BGP, DWDM, microwave, 4G/5G, tower, NOC, power, copper/DSL, CPE. |
| Parts catalog | ~30 | ONT units, patch cords, SFPs, splice trays, batteries, etc., with stock levels per van/depot. |
| Customer tiers | 6 | Hospital, Bank, Government, Enterprise, Premium residential, Residential — drives criticality weight. |
| Work orders | ~1,500 | Mixed channel, language, and quality. Bulk populates history/KPIs. |
| "Live demo" work orders | ~25–40 | A curated subset actually run through Claude during the demo, to keep latency and cost predictable. |
| Historical resolved tickets | ~1,500 | Embedded into ChromaDB for RAG grounding (fix taken, parts used, actual duration). |
| Alarm streams | 2 clusters | One ordinary; one **mass‑outage cluster of 6–8 co‑located alarms** for the correlation demo. |
| Pre‑seeded assignments/outcomes | ~800 | So the "before" KPIs and utilization charts have something to show on day one. |

### 5.2 How the generator stays realistic

- **Co‑location is real geometry:** the mass‑outage alarms share a parent OLT/site and fall inside a tight lat/long radius and a short time window, so the correlation logic has a genuine signal to find.
- **Skill ↔ issue coherence:** an FTTH LOS fault only matches technicians who actually hold FTTH/OTDR certs, so the feasibility filter visibly bites.
- **Messy text on purpose:** ~30% of orders are symptom‑described, missing a field, or mixed‑language, so Agent 1's confidence/routing has something to do.
- **Deterministic seed:** a fixed random seed makes every demo run reproducible — important for a clean client demo and for the determinism tests.

### 5.3 What you meter

Only the **live demo** orders (~25–40) hit Claude. At that volume the cost is negligible and latency is a few seconds per order. The other ~1,500 orders exist only as rows for history/KPIs and are never sent to the model.

---

## 6. Running it on a 16 GB Apple‑Silicon Mac

### 6.1 The local stack (all free / open‑source)

| Component | Local choice | Footprint |
|---|---|---|
| API / backend | Python 3.11 + FastAPI + Uvicorn | ~300–600 MB |
| Optimizer | OR‑Tools + SciPy | loaded in the backend process |
| Orchestration | LangGraph | in‑process |
| Database | **Postgres.app** (or Postgres in a container) | ~150–300 MB |
| Cache / events | **Redis** via Homebrew (or container) | ~30–80 MB |
| Vector store | ChromaDB (local persistent) | included in backend |
| Embeddings | sentence‑transformers `all-MiniLM-L6-v2` on **MPS** (Apple GPU) | model ~90 MB, ~0.5–1.5 GB resident with runtime |
| Dispatcher UI | React 18 + Vite + TypeScript + Tailwind | dev server ~400–700 MB |
| Technician app | React PWA | served by the same dev server |
| LLM | **Claude API** (`claude-sonnet-4-6`, `claude-haiku-4-5-20251001`) | runs in the cloud — ~0 local RAM |

### 6.2 RAM budget (why it fits)

| Running | Approx RAM |
|---|---|
| macOS + your usual apps | 3–5 GB |
| Postgres + Redis | ~0.2–0.4 GB |
| Backend + OR‑Tools + ChromaDB + embedding model (on MPS) | ~1–2 GB |
| Vite dev server | ~0.4–0.7 GB |
| Browser (a few tabs) | ~1–2 GB |
| **Total active** | **~6–10 GB** |

You have headroom on 16 GB. The embedding model is the only ML thing in memory and it's tiny.

### 6.3 Two practical recommendations for a 16 GB Mac

1. **Avoid Docker Desktop's overhead.** Its background VM can eat ~2 GB before you've started anything. Prefer **native installs** (Postgres.app + Homebrew Redis) or the lighter **OrbStack** if you want containers. Keep the heavy `docker compose` profile for a beefier machine or production.
2. **Use MPS for embeddings.** Point sentence‑transformers at the `mps` device so the Apple GPU does the encoding; it's faster and keeps CPU free for the optimizer.

### 6.4 LLM: cloud (recommended) vs offline (optional)

- **Claude API (recommended, and what the design assumes):** needs an API key and internet. Keeps your laptop's RAM free, gives you the best extraction/explanation quality, and matches the production architecture exactly. Demo cost at ~25–40 orders is negligible.
- **Fully offline via Ollama (optional fallback):** if you must demo with no internet, run a small quantized instruct model locally (e.g., an 8B at Q4 ≈ 5–6 GB resident, or a 3B ≈ 2–3 GB). On 16 GB this works but the local model becomes the dominant RAM user, so close the browser‑heavy tabs and expect lower extraction quality than Claude. Keep Claude as primary; treat Ollama as a "no‑Wi‑Fi" safety net.

### 6.5 Bring‑up order

1. Start Postgres and Redis (native or OrbStack).
2. `pip install` backend deps; run Alembic migrations.
3. Run `seed.py` to generate the synthetic world (and embed history into ChromaDB).
4. Export your Claude API key.
5. Start the FastAPI backend (Uvicorn).
6. Start the Vite dev server for the dispatcher UI and the technician PWA.
7. Open the queue, run the "Fiber Outage Day" script from §2.

(The prior package ships a Docker Compose file and runbook; on 16 GB, the native path in §6.3 is lighter.)

---

## 7. POC scope boundaries

**In scope:** the three agents end to end, alarm correlation on synthetic data, the 7 screens, KPIs + truck‑roll, audit log, the state machine, per‑job (greedy) dispatch, single‑region data, Claude API for the LLM.

**Out of scope (named roadmap, see Doc 02 §8):** fleet‑wide/global batch optimization, predictive maintenance, multi‑technician crew dispatch, weather intelligence, an open natural‑language executive copilot, live OSS/NOC/CRM integrations, real telephony/email intake, drag‑to‑reassign on the board, production observability stack, and any real customer data.

---

## 8. Build sequence (milestones)

1. **M0 — Data foundation.** Postgres schema + `seed.py` + ChromaDB history embedding. *(Unblocks everything; the demo's realism lives here.)*
2. **M1 — Agent 1 live.** Wire the LLM pipeline to the contract; verify multilingual extraction + routing on the curated subset.
3. **M2 — Agent 2 end to end.** Optimizer (already built) behind the API; Claude narration; slot locking.
4. **M3 — State machine + PWA.** Accept/decline/status, outcome capture, decline → disruption event.
5. **M4 — Event substrate + Agent 3.** Redis pub/sub, disruption detection, re‑optimize slice, three options.
6. **M5 — Alarm correlation.** Correlation worker over the seeded cluster; parent incident + major‑incident flag.
7. **M6 — Screens + metrics.** The 7 React screens wired to the contracts; KPI + audit views.
8. **M7 — Demo hardening.** Reproducible seed, scripted run, fallbacks (haversine for maps, cached LLM responses), E2E test pass.

---

## 9. Risks & demo‑day safeguards

- **LLM latency/variance on stage.** Pre‑warm and optionally **cache** the live‑subset responses so the demo is instant and identical every run; keep Haiku for the high‑volume classify path.
- **Maps quota / no internet.** The code's **haversine fallback** means ETAs still compute with zero map spend or connectivity.
- **Optimizer infeasibility.** If the filter eliminates everyone (over‑tight constraints), surface a clear "no eligible technician — relax constraint X" state rather than crashing.
- **Double‑booking.** Slot locks in Redis; a guard test covers it.
- **Determinism.** Fixed seed + deterministic solver → the same demo every time. (A real bug was already caught here: alternate weight profiles must sum to 1.0; the built code enforces it.)
- **Scope creep.** The four 📝 narrative sections and all roadmap agents stay out of the build; protect the clean three‑agent run above all.
