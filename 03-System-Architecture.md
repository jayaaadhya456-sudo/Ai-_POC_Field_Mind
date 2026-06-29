# 03 · System Architecture

**Product:** FieldMind AI · **Scope:** End-to-end system design (logical, deployment, data flow). AI internals are detailed in [04-AI-Architecture.md](04-AI-Architecture.md).

---

## 1. Architecture at a Glance

FieldMind AI is a **cloud-native, microservices** platform with three planes:

1. **Experience plane** — web dashboard, technician mobile app, customer portal.
2. **Service plane** — domain microservices behind an API gateway, communicating via REST + an event bus.
3. **Intelligence plane** — the AI Dispatcher Agent, ML model services, the optimization engine, and the RAG/explainability stack.

Cross-cutting: identity/auth, observability, integration connectors, and data stores.

---

## 2. Logical Architecture (C4 — Container level)

```mermaid
flowchart TB
    subgraph EXP["Experience Plane"]
        WEB["Web Dashboard<br/>(React + Tailwind)<br/>Dispatcher / Manager / Admin"]
        MOB["Technician Mobile App<br/>(React Native / PWA)"]
        CUST["Customer Portal + Chat<br/>(React)"]
    end

    GW["API Gateway + BFF<br/>(REST, WebSocket, Auth)"]
    IDP["Identity Provider<br/>(OAuth2 / OIDC, RBAC)"]
    BUS["Event Bus<br/>(Kafka / Redis Streams)"]

    subgraph SVC["Service Plane (Microservices · FastAPI)"]
        S_CUST["Customer Service"]
        S_WO["Work Order Service"]
        S_TECH["Technician Service"]
        S_DISP["Dispatch Orchestrator"]
        S_SCHED["Schedule / Routing Service"]
        S_NOTIF["Notification Service"]
        S_INV["Inventory / Parts Service"]
        S_ANALYTICS["Analytics & KPI Service"]
        S_FEEDBACK["Feedback / Sentiment Service"]
    end

    subgraph AI["Intelligence Plane"]
        AGENT["AI Dispatcher Agent<br/>(LLM + tool-use, LangChain)"]
        ML["ML Model Service<br/>(duration / SLA / skill / demand)"]
        OPT["Optimization Engine<br/>(Google OR-Tools)"]
        RAG["RAG + Explainability<br/>(LLM + Vector DB)"]
    end

    subgraph DATA["Data Stores"]
        PG[("PostgreSQL<br/>+ PostGIS<br/>(operational)")]
        VEC[("Vector DB<br/>(Chroma / Pinecone)")]
        TS[("Time-series / cache<br/>(Redis)")]
        DWH[("Analytics warehouse<br/>(read replica / OLAP)")]
        OBJ[("Object store<br/>(photos, reports)")]
    end

    subgraph INTEG["Integrations"]
        MAPS["Google Maps Platform"]
        WX["Weather API"]
        CRM["CRM (Salesforce/Dynamics)"]
        ERP["ERP / Inventory"]
        IOT["IoT / Telemetry"]
        COMMS["SMS / Email / WhatsApp"]
    end

    WEB <--> GW
    MOB <--> GW
    CUST <--> GW
    GW <--> IDP
    GW <--> SVC
    GW <-->|"live updates"| BUS

    SVC <--> BUS
    S_DISP --> AGENT
    AGENT --> ML
    AGENT --> OPT
    AGENT --> RAG
    AGENT --> S_TECH
    AGENT --> S_INV
    S_SCHED --> OPT
    S_DISP --> S_SCHED

    SVC <--> PG
    RAG <--> VEC
    SVC <--> TS
    S_ANALYTICS <--> DWH
    S_WO --> OBJ

    S_SCHED --> MAPS
    S_DISP --> WX
    S_CUST <--> CRM
    S_INV <--> ERP
    S_WO <--> IOT
    S_NOTIF --> COMMS
```

### ASCII fallback (high-level)

```
[ Web ] [ Mobile ] [ Customer ]
      \     |       /
        [ API Gateway / BFF ] --- [ Identity (OIDC/RBAC) ]
                 |
   ┌─────────────┼───────────────────────────── Event Bus ──────────┐
   |             |                                                   |
[Customer][WorkOrder][Technician][Dispatch Orchestrator][Schedule][Notify][Inventory][Analytics][Feedback]
                                   |          \            \
                          [AI Dispatcher Agent] [Optimizer] [ML Models] [RAG/Explain]
                                   |
   Data: PostgreSQL+PostGIS | Vector DB | Redis | Warehouse | Object store
   Integrations: Maps | Weather | CRM | ERP | IoT | SMS/Email
```

---

## 3. Component Responsibilities

| Component | Responsibility | Key tech |
|-----------|----------------|----------|
| **API Gateway + BFF** | Single entry; routing, authn/z, rate-limit, request shaping per surface; WebSocket fan-out for live updates. | Kong/NGINX or FastAPI gateway |
| **Customer Service** | Profiles, contracts, SLAs, warranty, customer 360. | FastAPI + PostgreSQL |
| **Work Order Service** | WO CRUD, lifecycle/state machine, history, attachments, audit. | FastAPI + PostgreSQL + Object store |
| **Technician Service** | Profiles, skills, certs, availability, live location, performance, van inventory. | FastAPI + PostgreSQL/PostGIS + Redis |
| **Dispatch Orchestrator** | The "brain stem." Receives triaged WOs, invokes the AI Agent, applies autonomy policy, commits assignments, handles overrides & emergencies. | FastAPI, orchestrates AI plane |
| **Schedule / Routing Service** | Per-technician route sequencing, ETA, drag-to-reassign, calls optimizer + maps. | FastAPI + OR-Tools + Maps |
| **Notification Service** | Templated, AI-generated, multi-channel messaging; customer ETA/track links. | FastAPI + COMMS providers |
| **Inventory / Parts Service** | Parts catalog, van stock, depot stock, parts requests/reservations. | FastAPI + PostgreSQL (+ERP) |
| **Analytics & KPI Service** | Aggregates events → KPIs, before/after, dashboards. | FastAPI + warehouse |
| **Feedback / Sentiment Service** | Ratings capture, sentiment model, feeds performance scores. | FastAPI + ML |
| **AI Dispatcher Agent** | LLM-driven reasoning + tool-use to understand, predict, and decide. | LangChain + Claude/GPT |
| **ML Model Service** | Hosts duration / SLA-breach / skill / demand / sentiment / performance models. | FastAPI + scikit-learn/XGBoost |
| **Optimization Engine** | Constraint-based assignment & routing. | Google OR-Tools (CP-SAT/VRP) |
| **RAG + Explainability** | Grounded NL explanations & operational Q&A over live + vectorized data. | LLM + Vector DB |

---

## 4. Key Architectural Decisions (ADRs in brief)

| # | Decision | Rationale | Trade-off |
|---|----------|-----------|-----------|
| ADR-1 | **Microservices over monolith** | Independent scaling (optimizer & AI are heavy), team autonomy, fault isolation. | More ops complexity; POC runs them as modular services in one repo, deployable separately. |
| ADR-2 | **Event-driven core** (event bus) | Dispatch reacts to a stream of real-world events (location, traffic, status) → loose coupling, replayable. | Eventual consistency; need idempotency. |
| ADR-3 | **Agent orchestrates, services own data** | The AI agent reasons but never owns state; it calls domain services as tools. Keeps AI swappable and data authoritative. | Extra hops; mitigated by caching. |
| ADR-4 | **Optimizer separate from agent** | LLMs are great at understanding/explaining, terrible at combinatorial optimization. Use OR-Tools for math, LLM for language/judgment. | Two systems to integrate; clear boundary keeps each strong. |
| ADR-5 | **PostgreSQL + PostGIS as system of record** | Relational integrity for WOs/SLAs + native geospatial for proximity queries. | Geo at extreme scale may need a dedicated geo store later. |
| ADR-6 | **RAG for explainability** | Explanations must cite *your* data, not model priors → grounded, trustworthy. | Vector store + sync pipeline to maintain. |
| ADR-7 | **Human-in-the-loop autonomy policy** | Trust & safety: autonomy is configurable per WO type/priority. | Requires policy engine; worth it for adoption. |
| ADR-8 | **Graceful AI degradation** | If LLM/optimizer down, fall back to rules + manual so ops never stops. | Maintain a rules fallback path. |

---

## 5. The Dispatch Decision — Data Flow (the critical path)

```mermaid
sequenceDiagram
    autonumber
    participant C as Customer
    participant GW as API Gateway
    participant WO as Work Order Svc
    participant DO as Dispatch Orchestrator
    participant AG as AI Dispatcher Agent
    participant ML as ML Models
    participant TS as Technician Svc
    participant INV as Inventory Svc
    participant MAP as Maps/Traffic
    participant OPT as Optimizer
    participant RAG as Explainability
    participant NO as Notification Svc

    C->>GW: Submit request ("internet down since morning")
    GW->>WO: Create Work Order (New)
    WO-->>DO: Event: WO created
    DO->>AG: Triage + decide
    AG->>AG: NLU: intent + classify issue
    AG->>ML: Predict skill, duration, SLA risk, parts
    ML-->>AG: skill=Fiber, dur=75m, parts=[ONT], SLA=4h
    AG->>TS: Find candidate techs (skill, available, near)
    TS-->>AG: candidate list + locations + scores
    AG->>INV: Check parts (van/depot)
    INV-->>AG: ONT in van of T-104, T-119
    AG->>MAP: Travel-time matrix (live traffic)
    MAP-->>AG: ETAs per candidate
    AG->>OPT: Optimize assignment under constraints
    OPT-->>AG: Best = T-104 (objective + alternatives)
    AG->>RAG: Generate explanation (grounded)
    RAG-->>AG: "T-104 chosen because…"
    AG-->>DO: Assignment + rationale + confidence
    DO->>WO: Commit assignment (Assigned)
    DO->>NO: Notify tech (push) + customer (ETA)
    NO-->>C: "Tech arriving ~10:45, track here"
```

---

## 6. Continuous Re-Optimization Loop

The schedule is **not** set-and-forget. The orchestrator subscribes to disruption events and re-optimizes affected partitions.

```mermaid
flowchart LR
    EV["Disruption events<br/>(traffic spike, delay,<br/>no-show, sick leave,<br/>emergency, reschedule,<br/>parts shortage)"] --> DET["Impact Detector"]
    DET -->|"affected jobs / SLA risk"| TRIG{"Re-optimize?"}
    TRIG -->|yes| OPT["Optimizer<br/>(re-solve region)"]
    OPT --> PROP["Propose changes"]
    PROP -->|"auto-commit policy"| COMMIT["Commit + notify"]
    PROP -->|"needs approval"| HUMAN["Dispatcher review"]
    HUMAN --> COMMIT
    COMMIT --> LEARN["Log outcome → learning signals"]
    TRIG -->|no| HOLD["Hold / monitor"]
```

Triggers: time cadence (e.g., every N minutes), event-driven (any disruption), and on-demand (dispatcher action).

---

## 7. Deployment Architecture

```mermaid
flowchart TB
    subgraph CLIENT["Clients"]
        B["Browser"]
        D["Mobile device"]
    end
    CDN["CDN / Static hosting<br/>(web + PWA assets)"]
    subgraph CLOUD["Cloud (K8s cluster)"]
        ING["Ingress / LB + WAF"]
        subgraph NS_APP["Namespace: app"]
            GWP["API Gateway pods"]
            SVCP["Domain service pods (autoscaled)"]
        end
        subgraph NS_AI["Namespace: ai"]
            AGP["Agent pods"]
            MLP["ML model pods (GPU optional)"]
            OPTP["Optimizer pods (CPU-heavy)"]
            RAGP["RAG pods"]
        end
        subgraph NS_DATA["Namespace: data"]
            PGsvc[("PostgreSQL (managed)")]
            REDIS[("Redis")]
            VECDB[("Vector DB")]
            KAFKA[("Event bus")]
            S3[("Object store")]
        end
    end
    LLMAPI["LLM API<br/>(Claude / GPT)<br/>or private VPC model"]
    EXT["External APIs<br/>Maps · Weather · CRM · ERP · Comms"]

    B --> CDN
    D --> CDN
    B --> ING
    D --> ING
    ING --> GWP --> SVCP
    GWP -.ws.- B
    SVCP <--> NS_DATA
    SVCP --> AGP
    AGP --> MLP
    AGP --> OPTP
    AGP --> RAGP
    AGP --> LLMAPI
    RAGP --> VECDB
    SVCP --> EXT
```

**POC deployment:** Docker Compose for local; single small Kubernetes cluster (or a managed container service) for the hosted demo. Managed PostgreSQL, Redis, and a Chroma instance. LLM via API. See [10-POC-Implementation-Plan.md](10-POC-Implementation-Plan.md).

---

## 8. Cross-Cutting Concerns

### 8.1 Security
- **AuthN/Z:** OIDC + JWT at the gateway; RBAC scopes per persona; service-to-service mTLS.
- **Data protection:** TLS in transit, AES-256 at rest, field-level encryption for PII/PHI.
- **LLM safety:** input sanitization, PII minimization before prompting, output validation, prompt-injection guardrails, optional private model hosting for sensitive verticals.
- **Audit:** immutable audit log of access + AI decisions + overrides.

### 8.2 Observability
- **Logs/metrics/traces:** OpenTelemetry → Grafana/Prometheus/Loki (or cloud-native).
- **AI telemetry:** every decision logs inputs, model versions, confidence, chosen + alternatives, latency, cost (tokens).
- **Alerting:** SLA-risk spikes, optimizer failures, model-drift, queue backpressure.

### 8.3 Resilience
- Stateless services autoscale; durable event log enables replay; idempotent assignment commits; circuit breakers around external APIs (Maps/LLM) with cached/last-known fallbacks; rules-based dispatch fallback if AI plane is degraded.

### 8.4 Multi-tenancy (production)
- Tenant isolation via row-level security + per-tenant config (vertical packs, weights, autonomy policy). POC is single-tenant with seeded demo data.

---

## 9. Technology Mapping (summary)

| Layer | Technology |
|-------|------------|
| Web frontend | React.js, Tailwind CSS, Mapbox/Google Maps JS, WebSocket |
| Mobile | React Native (or PWA for POC), local cache (SQLite/IndexedDB) |
| API / services | Python **FastAPI**, Pydantic, Uvicorn |
| Event bus | Kafka (prod) / Redis Streams (POC) |
| AI agent | **LangChain** + Claude (latest) / GPT, tool-calling |
| ML | scikit-learn, **XGBoost**, pandas; served via FastAPI |
| Optimization | **Google OR-Tools** (CP-SAT + routing) |
| RAG / Vector | **Chroma** (POC) / Pinecone (prod), embeddings model |
| Database | **PostgreSQL + PostGIS**, Redis cache |
| Object store | S3-compatible |
| Maps/Traffic | **Google Maps Platform** (Distance Matrix, Directions, Geocoding) |
| Deploy | **Docker**, Docker Compose (local), Kubernetes (hosted), CI/CD |

---

*Next: [04 · AI Architecture →](04-AI-Architecture.md)*
