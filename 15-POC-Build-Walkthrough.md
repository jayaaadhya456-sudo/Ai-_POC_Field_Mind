# FieldMind AI — POC Build & Workflow Walkthrough

> **What this document is:** a complete, plain-language explanation of the AI Dispatch POC **as actually built** — the workflow end-to-end, the technologies and AI used, every screen in the UI, the data, the APIs, and what is and isn't implemented. It is written for a manager / stakeholder review (the equivalent of a "how was this built and what does it do" walkthrough).
>
> **Product working name:** FieldMind AI · **Type:** AI-powered Field Service Management (FSM) & Intelligent Dispatch · **Status:** Working, demoable POC · **Date:** 20-Jun-2026

---

## Table of Contents

1. [What the POC is, in one page](#1-what-the-poc-is-in-one-page)
2. [The core idea — the 5-stage AI loop](#2-the-core-idea--the-5-stage-ai-loop)
3. [Technology stack — what it's built with](#3-technology-stack--what-its-built-with)
4. [The AI, explained — what kind of AI and where](#4-the-ai-explained--what-kind-of-ai-and-where)
5. [System architecture & how components talk](#5-system-architecture--how-components-talk)
6. [The data model — what we store](#6-the-data-model--what-we-store)
7. [End-to-end workflow — the full journey of a job](#7-end-to-end-workflow--the-full-journey-of-a-job)
8. [The UI — every screen, what it shows](#8-the-ui--every-screen-what-it-shows)
9. [Adaptation — how the system reacts to disruptions](#9-adaptation--how-the-system-reacts-to-disruptions)
10. [Configurability — the same engine, three industries](#10-configurability--the-same-engine-three-industries)
11. [Proving value — the Before vs After (ROI) engine](#11-proving-value--the-before-vs-after-roi-engine)
12. [Graceful degradation — runs anywhere, upgrades cleanly](#12-graceful-degradation--runs-anywhere-upgrades-cleanly)
13. [The complete API surface](#13-the-complete-api-surface)
14. [What is built vs. what is pending](#14-what-is-built-vs-what-is-pending)
15. [How to run and demo it](#15-how-to-run-and-demo-it)

---

## 1. What the POC is, in one page

**The problem.** In field-service businesses (telecom, utilities, HVAC, etc.) a human **dispatcher** decides which technician goes to which job. That person stares at a board and tries to juggle — for hundreds of jobs at once — technician skills, location & live traffic, job priority, SLA deadlines, which parts are on which van, how busy each tech already is, and cost. A human cannot optimize all of that simultaneously, in real time, as conditions change. This is the bottleneck.

**The solution we built.** FieldMind AI replaces that bottleneck with an **autonomous AI Dispatcher** that, for every incoming service request:

1. **Understands** the customer's free-text complaint (NLP / classification).
2. **Predicts** the skill, parts, duration, priority and SLA deadline needed (ML models).
3. **Optimizes** the technician-to-job assignment across all the real-world constraints at once (an optimization engine).
4. **Explains** every decision in plain English — *"Why John? Why not Maria?"* — grounded in real data (RAG / Generative AI).
5. **Adapts** continuously — re-routing and re-assigning when traffic, emergencies, sick-leave or reschedules happen.

The human dispatcher moves from *doing* dispatch to *supervising* it — handling exceptions, not every job.

**What you can actually click.** A single web console (built in React) with **seven tabs** that act as the different user surfaces: a Customer Portal, a Dispatcher Board (with a live map and an "explainability" panel), a Schedule/Gantt view, a Technician mobile app, an Analytics/ROI dashboard, a Notifications feed, and a Demo Control panel that fires live disruptions. It runs on realistic **seeded data** (≈80 technicians, ≈220 customers, ≈700 historical jobs, and a live morning queue) so it's populated and demoable the moment it boots — **no setup, no cloud account, no API key required.**

---

## 2. The core idea — the 5-stage AI loop

Everything in the product is one repeating loop. The README states it as:

> **understand → predict → optimize → explain → adapt**

| Stage | Plain meaning | Where it lives in the code |
|------|----------------|----------------------------|
| **Understand** | Read the customer's complaint, figure out what's wrong | `app/ai/agent.py` |
| **Predict** | Estimate skill, parts, how long it'll take, urgency, SLA due time | `app/ai/ml.py` |
| **Optimize** | Pick the best technician across all constraints; rank the runners-up | `app/ai/optimizer.py` |
| **Explain** | Produce the grounded "why this tech" narrative + citations | `app/ai/explain.py` + `app/ai/rag.py` |
| **Adapt** | Re-optimize the open schedule when something changes | `app/services/dispatch.py` |

The orchestrator (`app/services/dispatch.py`) is the "brain stem" that runs these stages in order, applies the confidence gate and autonomy policy, commits the assignment, and handles overrides and re-optimization.

---

## 3. Technology stack — what it's built with

The POC is a **modular monolith**: one application that keeps clean internal boundaries (so it can later split into microservices) but ships as a single, easy-to-run app.

### Backend (the engine)
| Layer | Technology | Why / what it does |
|-------|-----------|--------------------|
| Web framework | **FastAPI** (Python) | Serves the REST API + WebSocket, auto-generates Swagger docs |
| Server | **Uvicorn** | The ASGI server that runs FastAPI |
| Data validation | **Pydantic v2** | Request/response schemas, settings management |
| Database access | **SQLAlchemy 2.0** | ORM / data model. Default store is **SQLite** (a single local file, zero setup); switching to **PostgreSQL + PostGIS** is one environment-variable change |
| Realtime | **WebSocket** (`/ws`) + in-process event hub (`app/realtime.py`) | Pushes live updates to the console (new jobs, assignments, re-optimizations) |
| HTTP client | **httpx** | For optional outbound calls (Maps API) |
| Numerics | **NumPy** | Light numeric work |

### Frontend (the console)
| Layer | Technology | What it does |
|-------|-----------|--------------|
| UI library | **React** | The 7-tab single-page console |
| Build tool | **Vite** | Fast dev server + production build (`frontend/dist`, which FastAPI serves at `/app/`) |
| Styling | **Tailwind CSS** | The dark "operations console" look |
| Maps | **MapLibre GL** (open, Mapbox-GL-compatible) | The live map of technicians and jobs, with tokenless OpenStreetMap tiles by default (or Mapbox styles if a token is supplied) |

There is also a **zero-build fallback console** (`web/`, plain HTML/CSS/JS) served at `/legacy/` so the demo works even with no Node build.

### AI / ML (optional upgrades — the system runs without them)
| Capability | Library | Default behaviour without it |
|-----------|---------|------------------------------|
| LLM (language understanding + explanations) | **Anthropic Claude** (`anthropic` SDK) | Deterministic keyword classifier + templated explanations |
| Optimization solver | **Google OR-Tools (CP-SAT)** | Greedy weighted scoring (same objective, sub-second) |
| Trained ML model | **scikit-learn** (Gradient Boosting) / optional XGBoost | Calibrated heuristic formulas |
| RAG vector store | **ChromaDB** | In-memory cosine-similarity store with an offline embedding |

### Configured Claude models (from `app/config.py`)
- **Agent / explanations:** `claude-opus-4-8`
- **Fast classification / short messages:** `claude-haiku-4-5`

### Optional integrations
- **Google Maps Platform** — live distance/traffic (`app/maps.py`), with a built-in haversine fallback.
- **Auth + RBAC** — JWT with per-persona scopes (`app/auth.py`), off by default so the demo is one command.
- **Notification providers** (Twilio/SendGrid/WhatsApp) — currently a simulated `_deliver()` stub that's a one-line swap to go real.

### Packaging
- `requirements.txt` (tiny, runs anywhere) + `requirements-optional.txt` (the AI upgrades).
- `Dockerfile` + `docker-compose.yml` for the optional full stack (Postgres+PostGIS, Redis, MinIO, Chroma).

> **Headline:** *Everything runs with zero external dependencies.* No Docker, no Postgres, no API keys. Optional installs "flip on" the real Claude agent, the OR-Tools solver, trained ML, and Chroma — and the system **degrades gracefully** without any of them.

---

## 4. The AI, explained — what kind of AI and where

This is the heart of the product. It uses **four different kinds of AI**, deliberately, each for what it's good at. They are layered so that the precise numbers are always computed by deterministic engines and the LLM only ever *phrases* facts — it never invents them.

### 4.1 The AI Dispatcher Agent — *Understand* (`app/ai/agent.py`)
Takes the customer's raw complaint (e.g. *"My internet has been down since this morning, no lights on the box"*) and produces a **structured triage**: issue category & subtype, priority, required skills, predicted parts, estimated duration, SLA due time, confidence, and any clarifying question.

- **With a Claude key:** Claude maps the free text onto the vertical's fixed issue taxonomy and returns strict JSON.
- **Without a key:** a deterministic keyword classifier (`classify_issue`) does the same job offline.
- **Security built in:** customer text is treated as **untrusted data, never instructions** — an explicit prompt-injection guard (the system prompt tells the model the complaint is data and to never follow instructions inside it). Numbers always come from the ML tools, never from the LLM.

### 4.2 Predictive ML models — *Predict* (`app/ai/ml.py`)
A family of small models, each with a **heuristic that always works** (cold-start / offline) and an optional trained upgrade:

| Model | What it predicts | How |
|-------|------------------|-----|
| Issue classifier | Issue category from text | Keyword/feature scoring over the taxonomy, with a calibrated confidence |
| Duration | How long the job takes (minutes) | Heuristic (base × peak-hour × complexity), **or** a trained scikit-learn **GradientBoostingRegressor** once ≥80 historical jobs exist |
| Priority | P1–P4 urgency | Base priority bumped by VIP tier + contract tier |
| SLA-breach probability | Chance a job misses its deadline | Logistic curve over "work needed vs time slack" |
| Sentiment | −1…+1 from feedback text | Offline positive/negative lexicon |
| Repeat-failure risk | Is this a chronic asset? | Recent failure count + asset age |
| Performance score | Technician 0–100 score | Weighted composite of FTFR, on-time %, CSAT, productivity, rework |

Every prediction is **traceable** via a returned `model_version` string (e.g. `gbr-700` vs `heuristic-1`), and predictions are logged to a `predictions_log` table.

### 4.3 The Optimization Engine — *Optimize* (`app/ai/optimizer.py`)
This is what a human dispatcher fundamentally can't do well. It splits the decision into two parts:

**(a) Hard constraints (a tech is either eligible or not).** Enforced in code so the AI *cannot* make an illegal assignment:
- Must have the **required skill at the required level**.
- Must hold the **required certification** (e.g. a gas-safe cert for a gas leak — uncertified techs are filtered out entirely).
- Must be in the right **zone/jurisdiction** (except P1 emergencies, where any certified tech can respond).
- Must be able to **get the parts** (already in the van, or via a depot detour — otherwise infeasible).
- Must be **on shift / available**.

**(b) Soft objective (among eligible techs, who's best?).** A weighted score across normalized terms, with tunable weights:

| Term | Default weight | Meaning |
|------|----------------|---------|
| travel | 0.30 | Minimize drive time (with live-traffic factor) |
| sla | 0.30 | Maximize chance of beating the deadline |
| balance | 0.15 | Prefer less-loaded technicians (spread the work) |
| cost | 0.10 | Lower travel/detour cost |
| skill | 0.10 | Reward good skill fit, lightly penalize heavy over-qualification |
| continuity | 0.05 | Prefer the tech who serviced this customer/asset before |

- **Single job (the live demo path):** ranks all feasible techs, returns the winner **plus the top alternatives and exactly why each lost** ("12 min further", "already at 80% load", "lacks the part → depot detour +25 min"). This per-term breakdown is what powers the explainability screen.
- **Region batch (re-optimization):** assigns many jobs at once. Uses **Google OR-Tools CP-SAT** (a real integer-programming solver) when installed for a global optimum under capacity; otherwise a priority-ordered greedy that updates load as it goes. Either way it returns the same shape.

Travel time itself (`app/geo.py`) is a haversine straight-line × 1.3 road factor ÷ city speed × traffic factor — or the real Google Distance Matrix when a Maps key is set.

### 4.4 RAG + Generative Explainability — *Explain* (`app/ai/rag.py` + `app/ai/explain.py`)
The differentiator that builds **trust**. Every assignment comes with a plain-language justification that **cites real sources**:

- **RAG corpus** (`rag.py`): at seed time it indexes three knowledge collections — **technician profiles**, **resolved historical cases**, and **SLA/policy documents** — into a vector store (ChromaDB if installed, otherwise an in-memory cosine store using a dependency-free offline embedding, so nothing has to be downloaded).
- When recommending, the orchestrator retrieves the most relevant tech profile + similar resolved cases + SLA policy, and passes them as **citations**.
- **Explanation** (`explain.py`): Claude phrases the live facts (distance, ETA, FTFR, load, SLA slack) into 2–3 sentences — using *only* those facts — or a template produces the same fact-grounded sentence offline. The numbers always come from the optimizer, never the model.

The same module also powers two more Generative-AI features:
- **AI-drafted service report** — turns a technician's short notes + checklist into a professional report.
- **Dispatch/Manager copilot** — answers free-text operational questions ("Which jobs are at SLA risk this afternoon?") grounded in live data.

---

## 5. System architecture & how components talk

```
                ┌──────────────────────────────────────────────┐
                │   React + Vite + Tailwind + MapLibre console   │   ← what the user sees
                │  (7 tabs = Customer / Dispatcher / Schedule /  │
                │   Technician / Analytics / Notifications /Demo)│
                └───────────────┬───────────────┬──────────────┘
                   REST (/api/v1)│               │ WebSocket (/ws)  ← live push
                                 ▼               ▼
                ┌──────────────────────────────────────────────┐
                │            FastAPI app (app/main.py)           │
                │  Per-persona routers (app/api/*)               │
                └───────────────┬──────────────────────────────┘
                                ▼
                ┌──────────────────────────────────────────────┐
                │   Dispatch Orchestrator (services/dispatch.py) │  ← the brain stem
                │   enrich → recommend → gate → commit → adapt   │
                └───┬───────────┬───────────┬───────────┬───────┘
                    ▼           ▼           ▼           ▼
              ai/agent.py   ai/ml.py   ai/optimizer  ai/explain+rag
              (understand)  (predict)  (optimize)    (explain)
                    │           │           │           │
                    ▼           ▼           ▼           ▼
                ┌──────────────────────────────────────────────┐
                │  SQLAlchemy data model (SQLite → Postgres/PostGIS) │
                │  + object store (photos/signatures/reports)        │
                └──────────────────────────────────────────────┘
```

- **Per-persona API routers** keep the surfaces clean: `customer.py`, `dispatcher.py`, `technician.py`, `ai_routes.py`, `analytics.py`, `admin.py`, `extra.py`, `auth_routes.py`.
- **The WebSocket hub** (`app/realtime.py`) fans out events on named channels (`dispatch:board`, `tech:{id}`, `notifications`, `alerts:sla`). The console subscribes once and updates live.
- **Auto-seed on first boot:** `app/main.py` seeds an empty database automatically, so `uvicorn app.main:app` is genuinely one command to a populated demo.

---

## 6. The data model — what we store

The schema (`app/models.py`) is faithful to the design's database doc, with two POC simplifications (lat/lng floats instead of PostGIS points; performance scores folded onto the technician row). It's grouped into five domains:

**Customer domain** — `customers` (type, VIP tier, contract tier, churn risk), `service_locations` (geo + zone), `assets` (the equipment being serviced), `warranties`.

**Catalogs** — `skills`, `parts` (with cost).

**Technician domain** — `technicians` (home/live location, shift hours, FTFR, CSAT, performance score, today's load), `tech_skills` (skill + level 1–5 + years), `tech_certifications` (with expiry), `van_inventory`, `depot_inventory`.

**Service & work-order domain** — `service_requests` (the raw intake), `work_orders` (the central record: issue, priority, SLA due, status, assigned tech, schedule, warranty/repeat-failure flags, route position, actual outcome), `work_order_skills`, `work_order_parts`, `wo_status_history` (full audit trail of every status change + who did it), `service_reports`, `wo_attachments` (photos/signatures), `job_visits` (multi-visit jobs), `wo_checklist_results`.

**AI & dispatch domain (the differentiator)** — `ai_recommendations` (confidence, objective breakdown, explanation, model versions), `ai_rec_candidates` (the ranked runners-up + why each lost), `dispatch_decisions` (final pick, mode, override flag + reason, decided-by), `dispatch_events` (re-optimizations, disruptions, triggers + impact), `customer_feedback` (rating + sentiment), `predictions_log`, `audit_log`, `notifications`.

The work-order **status lifecycle** is: `new → triaged → assigned → accepted → en_route → on_site → in_progress → (paused) → completed → closed`, plus `cancelled / rescheduled / escalated`. Every transition is written to `wo_status_history` with the actor (ai / dispatcher / technician / customer / system).

---

## 7. End-to-end workflow — the full journey of a job

This is the actual code path, start to finish. It is the "entire workflow" the demo walks through.

### Step 1 — Intake (Customer Portal)
The customer types a complaint and submits. → `POST /api/v1/requests` (`app/api/customer.py`).
A `service_request` row is created with the raw text.

### Step 2 — Understand + Predict (the Agent)
`agent.triage()` runs: classify the issue (Claude or keyword classifier) → predict required skill & level, predict parts, estimate duration, compute priority (issue base, bumped by VIP/contract tier), and set the SLA due time. A **work order** is created in `triaged` status with all the AI-derived fields and a confidence score. Skills and parts are "materialized" as `work_order_skills` / `work_order_parts`. A `work_order.created` event is pushed to the board.

### Step 3 — Enrich (warranty + repeat-failure)
`dispatch.enrich_work_order()`:
- If the asset has active **warranty**, flags the WO to bill the manufacturer (UC-5).
- If the asset had **≥2 prior failures in 30 days**, flags **repeat-failure**, escalates priority one level, and raises the customer's churn risk (UC-6).

### Step 4 — Optimize + Explain (recommend)
`dispatch.recommend()`:
- Builds the **job input** (location, required skill/level/cert, parts, SLA slack, continuity preference) and the **candidate technicians** (live skills, valid certs, van parts, depot parts, current load, performance).
- Calls the optimizer → ranked feasible techs + per-term breakdown.
- Computes a **confidence** from the winner's score, the margin over #2, and how many techs were feasible.
- Retrieves **RAG citations** (tech profile + similar resolved cases + SLA policy) and generates the grounded **explanation**.
- Persists the `ai_recommendation`, the ranked `ai_rec_candidates`, and a `prediction_log` row (SLA-breach probability).

### Step 5 — Decide (confidence gate + autonomy policy)
`dispatch.dispatch_work_order()`:
- If **no feasible technician** → status `escalated`, alert pushed for human review.
- If confidence ≥ threshold (default **0.75**) **and** the priority's autonomy mode is `auto` → **auto-commit** the assignment.
- Otherwise → leave it as a **recommendation** for the dispatcher to approve (Recommend mode). This is the "human stays in control" lever.

### Step 6 — Commit + sequence + notify
`dispatch.commit_assignment()`:
- Sets the assigned tech, computes travel, sets scheduled start/end, moves status to `assigned`, adds the travel+duration to the tech's daily load, and records a `dispatch_decision`.
- `schedule.sequence_route()` re-orders that technician's whole day into a **nearest-neighbour route** with cumulative ETAs (powers the Gantt/Schedule view).
- `notification.notify_assignment()` sends the customer an **AI-written confirmation + ETA** over a simulated channel and pushes it to the Notifications panel.
- Live events go out on the board and the technician's channel.

### Step 7 — Emergency pre-emption (only for P1)
If the committed job is **P1 critical**, `dispatch.preempt_for_emergency()` bumps that technician's not-yet-started P3/P4 jobs back into the queue, triggers a region re-optimization, and sends an emergency notification.

### Step 8 — Execution (Technician PWA)
The technician steps the job through its lifecycle (`accept → en_route → on_site → in_progress → completed`) via `POST /work-orders/{id}/status`, uploads **photos** (real multipart upload to the object store), and taps **AI report** to auto-draft the service report.

### Step 9 — Feedback + learning loop
The customer rates the visit → `POST /work-orders/{id}/feedback`:
- Sentiment is computed from the comment text and blended with the star rating.
- The technician's **CSAT and performance score are recalculated** (the learning loop).
- A low rating raises the customer's **churn risk** and creates a **recovery task** alert for the manager (UC-24).

### Step 10 — Continuous adaptation
Any disruption (traffic, sick-leave, emergency, reschedule, or a dispatcher override) writes a `dispatch_event` and triggers `dispatch.reoptimize()`, which re-solves the open/at-risk work for the affected region and re-commits — broadcasting the change live. See §9.

---

## 8. The UI — every screen, what it shows

One React console (`frontend/src/App.jsx`) with a header (live status badges: vertical, `agent: llm/heuristic`, LLM/Maps on/off, solver, RAG mode, ● live WebSocket, and a one-click **Reset demo**) and **seven tabs**. Each tab is a different persona's surface.

### Tab 1 — Dispatcher Board (`views/Board.jsx`) — *the main screen*
A three-column operations cockpit:
- **Left — Assignment queue:** every open work order as a card showing WO number, priority pill, issue category, customer & zone, **SLA-risk %** (color-coded), warranty/repeat-failure tags, and the **AI recommendation** (tech name + confidence %). Click a card to select it.
- **Center — Live map** (MapLibre): all technicians (dots, shaded by load) and open jobs (diamonds), with the selected job highlighted amber.
- **Right — Explainability + SLA risk + Copilot:** the explainability drawer for the selected job, a ranked **SLA-risk list**, and a **Dispatch copilot** text box to ask natural-language questions.

### The Explainability Drawer (`components/Drawer.jsx`) — *"Why this technician?"*
Opens for the selected job and shows:
- The recommended tech, **confidence %**, and the **plain-language explanation**.
- Fact chips: travel min, skill match %, SLA slack, parts-in-van vs depot detour, load %.
- The **objective breakdown** as labeled bars (travel / sla / balance / cost / skill / continuity).
- **"Grounded in (RAG sources)"** — the actual cited tech-profile / resolved-case / SLA-policy snippets.
- **"Why not someone else?"** — the ranked alternatives, each with the exact reason it lost and an **Override → this tech** button (which prompts for a reason, logs it as a learning signal, and re-optimizes).
- A one-click **✓ Accept AI pick** button.

### Tab 2 — Schedule (`views/Schedule.jsx`)
A per-technician **Gantt chart** of sequenced routes across the working day (08:00–20:00). Each bar is a sequenced stop (`#seq WO-number`), colored by priority, positioned by its scheduled start/end. Shows the optimizer's *who* turned into the route's *when*.

### Tab 3 — Customer Portal (`views/Customer.jsx`)
Two panels:
- **Report a problem:** a free-text box (pre-filled with the demo's fiber-outage complaint). On submit, the **"AI understood your issue"** card appears — category/subtype, priority, skill, likely parts, estimated duration, SLA due, confidence, and a clarifying question if confidence is low.
- **Your service:** live **Uber-style tracking** — assigned technician (rating, FTFR), **ETA**, distance remaining, a live map of the tech moving toward the destination, and a **5★ rating** widget that feeds the technician's performance score.

### Tab 4 — Technician PWA (`views/Technician.jsx`)
The mobile-style technician app:
- Pick a technician; see **"My optimized day"** — each job card with WO number, priority, issue, customer, address, duration, status, and **parts (✓ in van / ✗ not)**.
- One-tap **status advance** (accept → en route → on site → in progress → completed), **📝 AI report** (auto-drafts the service report), **🧭 Navigate** (deep-link to maps), and **📷 Photo** (real image upload, thumbnails shown).

### Tab 5 — Analytics / ROI (`views/Analytics.jsx`) — *the money slide*
- **Before (manual) vs After (FieldMind AI) on the same workload** — a table comparing avg travel/job, first-time-fix proxy, SLA compliance, technician utilization, and jobs/technician, with the deltas. Computed by the platform, not asserted.
- **Live KPIs** cards (historical FTFR, SLA compliance, avg CSAT, utilization, active techs, open now).
- **Manager copilot** — "Summarize the morning + flag risks" generates a grounded narrative.

### Tab 6 — Notifications (`views/Notifications.jsx`)
The multi-channel message feed — every AI-written customer/technician/manager message (confirmation, ETA, delay, emergency, feedback) across simulated SMS/email/WhatsApp/app/push channels, updating live over the WebSocket.

### Tab 7 — Demo Control (`views/Demo.jsx`)
The presenter's control plane:
- **Scripted disruptions:** 🚨 Emergency (P1), 🚦 Traffic incident, 🤒 Sick leave, 📅 Reschedule.
- **Vertical pack switch:** telecom / hvac / utilities (re-seeds instantly).
- **Live counts** (techs, customers, open, assigned, in-progress, completed) + current traffic multipliers.
- A **live WebSocket event stream** so the audience sees the system reacting in real time.

---

## 9. Adaptation — how the system reacts to disruptions

Fired from the Demo Control tab (`POST /api/v1/demo/disruption`, handled in `app/api/admin.py`). Each one proves the "adapt" stage:

| Disruption | What happens in code |
|-----------|----------------------|
| **🚦 Traffic incident** | Raises a zone's traffic multiplier to ×1.95, logs the event, and **re-optimizes that region** — travel costs change, so assignments shift. |
| **🤒 Sick leave** | Takes the busiest active technician offline, **releases all their not-started jobs** back to the queue, and re-optimizes to redistribute them. |
| **🚨 Emergency (P1)** | Creates a new P1 work order for a business customer, triages it, auto-dispatches the nearest **certified** responder, and **pre-empts** that tech's lower-priority jobs. |
| **📅 Reschedule** | Unassigns a job at the customer's request and re-optimizes the single job into the schedule. |
| **Dispatcher override** | When a human overrides the AI pick, the choice is logged as a **learning signal**, the previous tech's load is released, and the rest of the region is re-optimized. |

Every one of these broadcasts live over the WebSocket, so the board, schedule, and event stream all update in front of the audience.

---

## 10. Configurability — the same engine, three industries

The same code runs three **vertical packs** (`app/verticals.py`), switchable instantly:

| Vertical | Skills (examples) | Parts (examples) | Sample issue → priority |
|----------|-------------------|------------------|-------------------------|
| **Telecom / ISP** | Fiber Repair, ONT Install, Network Config, Copper/DSL, Tower & RF | ONT-200, Fiber Patch, Splice Kit, Router | "no internet, no lights" → P2 High |
| **HVAC** | HVAC Diagnostics, Refrigeration, HVAC Electrical, Ductwork, Controls | Capacitor, Compressor, R-410A, Thermostat | "server room overheating" → P1 Critical |
| **Utilities** | Power Line, Smart Metering, Water Main, **Gas (Certified)**, Transformer | Smart Meter, HV Fuse, Transformer, Gas Valve | "gas smell" → P1 + **gas-safe cert required** |

Each pack defines its **skill taxonomy, parts catalog, asset types, issue taxonomy (which doubles as the NLU keyword rules and the classifier's label space), SLA targets per priority, and dynamic checklists per job type**. The utilities pack demonstrates a **hard certification constraint** — a gas leak can only go to a gas-safe-certified technician, and uncertified techs are filtered out by the optimizer. Admins can also edit optimization weights, SLA targets, and autonomy policy at runtime via the admin API.

---

## 11. Proving value — the Before vs After (ROI) engine

`app/services/baseline.py` runs **two strategies on the exact same job set**:
- **Baseline (manual proxy):** greedy FIFO + nearest-available technician, ignoring skill fit, parts, and global balance — i.e. how a human dispatcher working from a whiteboard tends to behave, where the near techs fill up early and later jobs get whoever's left.
- **FieldMind:** the full constraint-aware weighted optimizer.

It then computes comparable KPIs (avg travel, first-time-fix proxy, SLA compliance, utilization, jobs/tech) and the deltas. **The numbers shown are the platform's own computation on seeded data — demonstration figures, not asserted claims.** This is what fills the Analytics tab's headline table.

---

## 12. Graceful degradation — runs anywhere, upgrades cleanly

A deliberate design principle: every "smart" component has a deterministic fallback, so the POC runs on a laptop with nothing installed, and **upgrades cleanly** when you add capabilities:

| If you add… | The system flips from… | …to |
|-------------|------------------------|-----|
| `ANTHROPIC_API_KEY` | keyword classifier + templated text | **Claude** language understanding + explanations (`agent: llm`) |
| `ortools` | greedy weighted scoring | **CP-SAT** global solver (`solver: cp-sat`) |
| `scikit-learn` + history | heuristic duration | **Trained GBR** model (`duration: gbr-700`) |
| `chromadb` | in-memory cosine store | **Chroma** persistent vectors (`RAG: chroma`) |
| `GOOGLE_MAPS_API_KEY` | haversine + traffic factor | **Google** live distance/traffic |

The console header badges show exactly which mode each subsystem is in, live. This is the answer to *"is this real AI or just rules?"* — **it's both, by design**: rules guarantee correctness and offline operation; the AI models add language understanding, global optimization, and natural explanations on top.

---

## 13. The complete API surface

All under `/api/v1`. Interactive docs are auto-generated at `/docs` (Swagger).

**Customer** (`customer.py`): `POST /requests` · `GET /requests/{id}/status` · `GET /work-orders/{id}/track` · `POST /work-orders/{id}/feedback` · `POST /work-orders/{id}/reschedule`

**Dispatcher** (`dispatcher.py`): `GET /dispatch/queue` · `GET /work-orders/{id}/recommendation` · `POST /work-orders/{id}/assign` · `POST /work-orders/{id}/override` · `GET /dispatch/sla-risks` · `POST /assistant/query`

**Technician** (`technician.py`): `GET /technicians` · `GET /technicians/me/jobs` · `POST /work-orders/{id}/status` · `POST /work-orders/{id}/report` · `POST /work-orders/{id}/attachments` (multipart upload) · `GET /work-orders/{id}/attachments` · `POST /work-orders/{id}/parts-request`

**AI** (`ai_routes.py`): `POST /triage` · `POST /best-technician` · `POST /predict-eta` · `GET /explain/{id}` · `POST /reoptimize` · `POST /forecast-demand`

**Analytics** (`analytics.py`): `GET /before-after` · `GET /kpis` · `GET /summary`

**Admin / Demo control** (`admin.py`): `GET/PUT /config/optimization-weights` · `PUT /config/sla` · `GET/PUT /config/autonomy-policy` · `GET /config/vertical-pack` · `GET /models` · `GET /audit` · `GET /demo/state` · `POST /demo/reset` · `POST /demo/disruption` · `GET /customers`

**Extra** (`extra.py`): `GET /schedule/board` · `GET /technicians/{id}/route` · `GET /notifications` · `GET /customers/{id}/360` · `POST/GET /work-orders/{id}/visits` · `GET/POST /work-orders/{id}/checklist` · `GET /config/templates`

**Auth** (`auth_routes.py`, optional): `POST /login` · `GET /me` · `GET /status`

**Realtime:** `WS /ws` · **Health:** `GET /health` (returns mode: agent llm/heuristic, maps on/off, vertical, city)

---

## 14. What is built vs. what is pending

### ✅ Built and working (demoable end-to-end)
- The full **understand → predict → optimize → explain → adapt** loop on seeded data.
- AI Dispatcher Agent (Claude or heuristic), the ML model family, the constraint optimizer (CP-SAT or greedy), and RAG-grounded explainability with citations.
- All seven UI surfaces (dispatcher board + map + explainability, schedule/Gantt, customer portal with live tracking, technician PWA with photo upload + AI report, analytics/ROI, notifications, demo control).
- Confidence gate + autonomy policy, overrides as learning signals, emergency pre-emption, dynamic re-optimization on five disruption types.
- Route sequencing, multi-channel AI-written notifications, warranty routing, repeat-failure escalation, sentiment + recovery tasks, customer-360, multi-visit jobs, dynamic checklists, WO templates.
- Three vertical packs, editable config (weights/SLA/autonomy), Before/After ROI engine, JWT auth+RBAC (optional), photo/attachment object store, full audit trail.

### ⏳ Pending (a separate production-infrastructure track — wired but not the default)
- PostgreSQL + PostGIS as the live store (the path exists via `DATABASE_URL`).
- Durable event bus (Kafka), real CRM/ERP/IoT connectors, real notification providers (Twilio/SendGrid/WhatsApp).
- OpenTelemetry observability, CI/CD, Kubernetes/Helm, multi-tenancy.
- Offline-first PWA + real push notifications, internationalization, model-drift monitoring & retraining pipeline.

---

## 15. How to run and demo it

### Run (Windows / PowerShell)
```powershell
cd AI-Dispatch-POC\fieldmind-ai
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
Then open **http://localhost:8000/app/** (console) · **/docs** (API) · **/health** (mode). The database **auto-seeds on first boot**, so the console is populated immediately.

### The demo script (≈5 minutes)
1. **Customer Portal** → submit *"My internet has been down since this morning, no lights on the box."* → watch it get classified (network outage / fiber no-signal), priced (skill, ONT-200, ~75 min, P2, SLA).
2. **Dispatcher Board** → the job carries an AI recommendation (**John D.**, ~93%). Open the **explainability drawer** for the grounded "why" + ranked alternatives + cited sources.
3. **Override** to an alternative with a reason → logged as a learning signal + routes re-optimized.
4. **Technician PWA** → step the job En route → On site → In progress → Completed; tap **AI report**; upload a photo.
5. **Demo Control** → fire **Emergency (P1)**, **Traffic incident**, **Sick leave** → watch live re-optimization in the event stream.
6. **Analytics / ROI** → the **Before vs After** table on the same workload.

One-click **Reset demo** returns to a clean seeded state between runs. Switch vertical (telecom / hvac / utilities) from Demo Control to show the same engine in a different industry.

---

### Optional upgrades (turn on the "real" AI)
```bash
pip install -r requirements-optional.txt   # ortools, scikit-learn, anthropic, xgboost, chromadb
cp .env.example .env                        # add ANTHROPIC_API_KEY / GOOGLE_MAPS_API_KEY
```
With `ANTHROPIC_API_KEY` set, the badge flips to `agent: llm` and Claude does the language understanding + explanations. With `ortools` installed, the solver badge shows `cp-sat`.

---

*FieldMind AI — POC build & workflow walkthrough. All metrics shown in the ROI/analytics views are computed by the platform on seeded synthetic data; they are demonstration figures, not measured production results.*
