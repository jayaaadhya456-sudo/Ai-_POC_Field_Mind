# 02 — Architecture: POC to Production

**FieldMind — Field Service Optimization & AI Dispatch (Telecom)**
The production‑grade target architecture, *why* each choice is the right one, and the free/open‑source component you swap in to build the same thing on your laptop.

---

## 1. The architecture principles (non‑negotiables)

Everything below follows from five rules. If a future change violates one of these, it's wrong.

1. **Probabilistic and deterministic layers are separated.** Claude handles language (reading work orders, narrating decisions). A constraint solver handles math (who gets dispatched, how the day re‑plans). The LLM is **never** in the scoring or assignment path. This is what makes decisions fast, reproducible, cheap, and — critically for a telecom buyer's compliance team — auditable.
2. **One model provider.** Claude across all three agents. One data‑flow to document for GDPR/DPIA, one vendor for the AI Act story, and it aligns with the Anthropic Partner Network positioning.
3. **Hard constraints filter; soft objectives optimize.** Feasibility (certification, zone, shift, parts) eliminates ineligible technicians *before* any scoring. You can't out‑score your way past a missing fiber certification.
4. **Agents 2 and 3 are one engine.** Dispatch and reschedule are the same optimizer with different triggers (new work order vs disruption event) and a configurable weight profile — not two scoring systems that can drift apart.
5. **Event‑driven for anything "real‑time."** Rescheduling reacts to a stream of events (GPS, SLA timers, declines, emergencies); it is not a thing you poll.

---

## 2. Production target architecture (layer by layer)

### 2.1 Client layer

- **Dispatcher web app** — React 18 + Vite + TypeScript + Tailwind. *Why best:* a fast typed SPA whose API client is generated from the backend contracts, so the front end physically cannot drift from the API.
- **Technician app** — React PWA. *Why best:* installs to the home screen and reads geolocation without the cost and store‑approval friction of native iOS/Android builds — right for a workforce tool that needs to ship and iterate.

### 2.2 Edge / API layer

- **API gateway + load balancer** in front of **FastAPI** (Uvicorn workers under Gunicorn). *Why best:* FastAPI is async (matches the I/O‑bound LLM + Maps calls), and Pydantic v2 turns the inter‑agent contracts into enforced types with auto‑generated OpenAPI docs. TLS termination, rate limiting, and authentication live at the edge.

### 2.3 Orchestration layer

- **LangGraph** — each agent is a graph of small nodes (enrich → retrieve → extract → validate → score → explain). *Why best:* every node is independently testable with mocked I/O, agent boundaries stay clean, and retries/branches are explicit rather than buried in imperative code.

### 2.4 Reasoning layer (probabilistic)

- **Claude** — `claude-sonnet-4-6` for Agent 1 extraction and for the grounded explanations in Agents 2/3; `claude-haiku-4-5-20251001` for high‑volume classification/routing; `claude-opus-4-8` held in reserve for any step that ever needs maximum reasoning. *Why best:* strong structured‑output and multilingual extraction, and JSON is produced via **tool use / structured outputs** (schema‑validated) rather than fragile prompt tricks. One provider keeps the compliance surface small.

### 2.5 Decision core (deterministic) — the part most "AI" designs get wrong

- **Google OR‑Tools (CP‑SAT)** for batch/fleet optimization and **SciPy `linear_sum_assignment` (Hungarian)** for 1:1 assignment. *Why best:* sub‑second, free, and **fully reproducible** — same inputs, same answer, every time. Because the explanation Claude writes is narrating a real computed score rather than inventing a plausible reason, "explainable AI" here is actually true, which is the regulatory moat made concrete.

### 2.6 Data layer

- **PostgreSQL 16** (SQLAlchemy 2.0 + Alembic) as the system of record — work orders, technicians, skills, parts, assignments, outcomes, audit. *Why best:* relational integrity for a domain that is fundamentally relational, mature operations, clean migrations.
- **Vector store** for semantic skill/issue matching and historical‑ticket RAG. *Why best in production:* **pgvector** inside the same Postgres (one datastore to operate, transactional consistency) or a managed vector service at large scale.
- **Redis** for live state (the schedule board), caching (Maps results), assignment locks, and — in the POC only — the event bus.
- **Durable event bus** in production — **Azure Service Bus** (or Kafka). *Why best:* Agent 3's real‑time substrate needs delivery guarantees, ordering, and replay that Redis pub/sub does not provide.

### 2.7 Integration layer (production)

- **Maps** — Google Maps Distance Matrix + Directions for ETAs, Redis‑cached, with a haversine fallback.
- **Intake adapters** — CRM, OSS/NOC alarm feeds, telephony/IVR transcription, email/chatbot — normalized into the one work‑order schema.
- All third‑party content is **data, not instructions**, and PII is stripped/tokenized before anything reaches the model.

### 2.8 Cross‑cutting

- **Security:** OAuth/managed identity at the edge, JWT + RBAC (`dispatcher | technician | admin`), per‑decision audit logging.
- **Privacy/compliance:** EU data residency, DPIA‑ready data flows, explicit worker‑data handling, the human‑override path on every automated decision.
- **Observability:** structured JSON logging, metrics, and tracing.

### 2.9 Deployment (production)

- **Azure Container Apps** (EU region) for the backend and workers, **Azure Database for PostgreSQL**, **Azure Cache for Redis**, **Azure Service Bus** for the event bus. *Why best:* EU‑region managed services give you the data‑residency and operational story a European telecom buyer expects, with the AI Act / GDPR posture baked into the platform rather than bolted on in a slide.

### 2.10 Architecture diagram (Mermaid — paste into Excalidraw)

```mermaid
flowchart TD
  subgraph CLIENT["Client layer"]
    D1["Dispatcher web app - React"]
    D2["Technician PWA - React"]
  end

  subgraph EDGE["Edge and API"]
    G1["API gateway, LB, TLS, auth, rate limit"]
    A1["FastAPI service - async"]
  end

  subgraph ORCH["Orchestration with LangGraph"]
    O1["Agent 1 graph - Understanding"]
    O2["Agent 2 graph - Dispatch"]
    O3["Agent 3 graph - Reschedule"]
  end

  subgraph REASON["Reasoning - probabilistic"]
    L1["Claude Sonnet 4.6 - extract and explain"]
    L2["Claude Haiku 4.5 - high volume classify"]
  end

  subgraph DECIDE["Decision core - deterministic"]
    S1["Feasibility filter - cert, zone, shift, parts"]
    S2["Scoring - travel, SLA risk, criticality, load, FTF"]
    S3["Solver - Hungarian and OR-Tools CP-SAT"]
  end

  subgraph DATA["Data and services"]
    P1["PostgreSQL - system of record"]
    V1["Vector store - RAG and skill match"]
    R1["Redis - state, cache, locks"]
    B1["Event bus - Service Bus in prod"]
    M1["Maps API with haversine fallback"]
  end

  D1 --> G1
  D2 --> G1
  G1 --> A1
  A1 --> O1
  A1 --> O2
  A1 --> O3
  O1 --> L1
  O1 --> L2
  O1 --> V1
  O2 --> S1
  S1 --> S2
  S2 --> S3
  O2 --> L1
  O3 --> S1
  O3 --> L1
  S2 --> M1
  A1 --> P1
  A1 --> R1
  O3 --> B1
  B1 --> O3
  O1 --> P1
  S3 --> P1
```

The whole message is the colour‑free split: the **REASON** box (Claude) and the **DECIDE** box (solver) are different layers, and all three agents are entry points into one shared stack rather than three separate scoring systems.

---

## 3. POC = same shapes, free parts

The POC keeps the **exact same architecture** — the boxes don't move — and swaps each production component for a free or free‑tier equivalent you can run locally. That's what makes the POC a faithful preview rather than a throwaway.

| Concern | Production | POC (free / local on a 16 GB Mac) | Why the swap is safe for a POC |
|---|---|---|---|
| Compute / orchestration | Azure Container Apps | Native processes, or **OrbStack** / Docker Compose | Same containers, just local; OrbStack is far lighter than Docker Desktop on a Mac. |
| Database | Azure DB for PostgreSQL | **Postgres.app** or Postgres container | Identical engine and SQL; only the host changes. |
| Cache / state | Azure Cache for Redis | **Redis** via Homebrew or container | Same Redis API. |
| Vector store | pgvector / managed | **ChromaDB** (local persistent) | Same RAG pattern; swap the client at productionization. |
| Event bus | Azure Service Bus / Kafka | **Redis pub/sub** | Fine for a single‑node demo; production needs durability/replay, so this is the one component you *re‑platform*, not just rehost. |
| Maps / ETA | Google Maps APIs | Google free tier **or** the built‑in **haversine fallback** | Haversine gives plausible ETAs with zero spend and works offline; good enough to demonstrate the optimizer. |
| LLM | Claude API | **Claude API** (pay‑per‑token, negligible at demo volume) — or **Ollama** local for offline | Cloud keeps laptop RAM free and matches prod exactly; Ollama is the no‑Wi‑Fi fallback (lower quality, higher RAM). |
| Embeddings | managed / self‑hosted | **sentence‑transformers `all-MiniLM-L6-v2`** on MPS | Tiny model, runs on the Apple GPU; same embeddings approach. |
| Auth | Azure AD / managed IdP | Local **JWT + bcrypt** | Same token model; swap the issuer later. |
| Observability | App Insights / Datadog | **structlog** to console (+ optional local Prometheus/Grafana) | Same structured logs; ship to a managed sink in prod. |
| Object storage | Azure Blob | Local filesystem | Only relevant if you store attachments. |

**The one component to flag explicitly:** the **event bus**. Redis pub/sub is genuinely fine to *demonstrate* Agent 3, but it has no delivery guarantee, ordering, or replay. In production you move to Service Bus/Kafka. Say this out loud in the client conversation — it's the honest POC→prod boundary and a buyer's architect will respect that you named it.

---

## 4. The two flows the architecture has to serve

**Request/response (dispatch path):** client → gateway → FastAPI → Agent graph → (Claude for language, solver for the decision, Maps/RAG for inputs) → Postgres write + audit log → response to the dispatcher. Synchronous, sub‑second on the solver, a few seconds when Claude narrates.

**Event‑driven (reschedule path):** technician GPS/status, SLA timers, declines, and emergencies publish to the event bus → a worker detects a disruption that crosses a threshold → it re‑invokes the optimizer over the affected slice → produces options → notifies the dispatcher and re‑notifies technicians. Asynchronous and continuous. This is the substrate the source design was missing, and it's why "Event Monitoring Agent" needs plumbing (the bus + a worker), not just a box on a diagram.

---

## 5. 16 GB Mac RAM budget (architecture view)

| Running locally | Approx RAM |
|---|---|
| macOS + usual apps | 3–5 GB |
| Postgres + Redis | 0.2–0.4 GB |
| FastAPI + OR‑Tools + ChromaDB + embedding model (MPS) | 1–2 GB |
| Vite dev server (UI + PWA) | 0.4–0.7 GB |
| Browser | 1–2 GB |
| **Total active** | **~6–10 GB** |

Fits with headroom because the LLM is remote. The **only** thing that breaks the budget is choosing the Ollama offline path *and* keeping everything else open at once — in that case, run the local model and close the browser‑heavy tabs.

---

## 6. Security, privacy & EU compliance (the differentiator, made concrete)

Technician **GPS and performance data is worker personal data**. With a European deployment (and especially a German one) this brings **works‑council co‑determination** on employee monitoring on top of GDPR and the AI Act's human‑oversight requirements for decisions affecting workers. Most generic FSM vendors treat this as an afterthought; here it's product surface:

- **EU data residency** (EU‑region managed services).
- **DPIA‑ready data flows** with PII stripped/tokenized before the model sees anything.
- **Human override on every automated decision** (already in the design — keep it prominent in the UI).
- **Full decision audit logging** — inputs, scores, chosen option, operator action — which is simultaneously the AI Act evidence and the thing that lets you debug a dispatch.
- **Worker‑data transparency** suitable for a works‑council conversation.

---

## 7. Why this beats a "just put an LLM on it" design

A single LLM asked to score candidates and pick a technician is slower, **non‑deterministic** (a different answer on re‑run), more expensive per decision, and unauditable — you cannot show a reproducible decision trail. Splitting language from math fixes all four at once: you hit the sub‑second dispatch target, cost per decision drops to near zero, the same inputs always yield the same assignment, and the explanation is trustworthy because it describes a real calculation. That is the core architectural argument, and it's also the sales argument.

---

## 8. Productionization path (what actually changes POC → prod)

| Area | POC | Production change |
|---|---|---|
| Dispatch scope | Per‑job (greedy) | Fleet‑wide batch optimization via OR‑Tools CP‑SAT across the whole board. |
| Event bus | Redis pub/sub | Azure Service Bus / Kafka (durability, ordering, replay). |
| Vector store | ChromaDB | pgvector or managed vector service. |
| Maps | Haversine fallback / free tier | Full Maps with caching and quota management. |
| Intake | Synthetic seed | Live CRM / OSS‑NOC / telephony / email adapters. |
| Hosting | Local / OrbStack | Azure Container Apps (EU), managed Postgres/Redis. |
| Auth | Local JWT | Managed IdP / SSO. |
| Observability | structlog console | App Insights / Datadog with tracing + alerting. |
| SLA‑breach prediction | Time‑budget calculation (`time_remaining − (ETA + duration)`) | Trained predictive model on accumulated outcome data. |
| Confidence | Margin + input completeness | Same definition, tuned on real overrides. |
| Roadmap agents | Out of scope | Predictive maintenance, multi‑crew dispatch, weather intelligence, executive copilot — built on the same shared engine and event substrate. |

Note that several "production" items (fleet optimization, predictive SLA model, the roadmap agents) are **additive on the same architecture** — you're extending the decision core and the event substrate, not rebuilding. That's the payoff of getting the layering right in the POC.
