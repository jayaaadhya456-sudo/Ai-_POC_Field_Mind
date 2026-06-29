
# 02 · Product Requirements Document (PRD)

**Product:** FieldMind AI
**Status:** POC scope · **Owner:** Product Management · **Version:** 1.0

---

## 1. Goals & Non-Goals

### 1.1 Product goals
- **G1** — Automate ≥80% of routine dispatch decisions with no human touch.
- **G2** — Make every AI decision explainable in plain language.
- **G3** — Improve FTFR, utilization, travel, and SLA compliance to the targets in [12-Metrics-and-KPIs.md](12-Metrics-and-KPIs.md).
- **G4** — Keep a human dispatcher fully in control (override anything, anytime).
- **G5** — Be configurable across verticals without code changes (skills, SLAs, parts, rules).

### 1.2 Non-goals (POC)
- Not a full billing/invoicing/payroll system (integrate, don't replace).
- Not a CRM (integrate with Salesforce/Dynamics/etc.).
- Not a production-grade offline-first mobile app (POC uses online-first with a thin offline cache).
- Not building custom maps/traffic infrastructure (use Google Maps Platform).

---

## 2. Personas (summary)

Full detail in [08-Personas-and-User-Stories.md](08-Personas-and-User-Stories.md).

| Persona | Primary goal | Primary surface |
|---------|--------------|-----------------|
| **Customer** (Priya, residential / Operations Mgr, B2B) | Get the problem fixed fast, know when | Customer web/app + SMS |
| **Dispatcher** (Marcus) | Keep the board green; handle exceptions | Web dashboard |
| **Field Technician** (Dave) | Do more jobs with less hassle | Mobile app |
| **Service Manager** (Elena) | Hit SLAs, control cost, grow capacity | Analytics dashboard |
| **System Admin** (IT) | Configure, integrate, secure, monitor | Admin console |

---

## 3. Functional Requirements

Requirements are grouped by module. Each has an ID (`FR-x.y`), a priority (**MUST** / **SHOULD** / **COULD** — MoSCoW), and acceptance notes. **MUST** items are in POC scope.

### 3.1 Customer Management Module

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-1.1 | Maintain a **customer profile**: name, type (residential/B2B), contacts, addresses (multiple service locations), preferred contact channel, language, VIP/priority tier. | MUST |
| FR-1.2 | Store **service history** per customer/asset (past work orders, outcomes, repeat-failure flags). | MUST |
| FR-1.3 | Store **contracts & SLAs**: contract tier, covered assets, response/restore SLA targets, penalty terms, coverage hours. | MUST |
| FR-1.4 | Store **warranty information** per asset: coverage start/end, warranty type, what's covered. | MUST |
| FR-1.5 | Surface a **360° customer view** to dispatchers and technicians (profile + history + contract + open WOs). | SHOULD |
| FR-1.6 | Compute and display a **customer health / churn-risk** indicator from history + sentiment. | COULD |

### 3.2 Work Order Management Module

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-2.1 | Create a **work order** with: WO ID, customer, service location (geo), issue description (free text), channel, created-at. | MUST |
| FR-2.2 | AI-derived fields: **issue category**, **priority**, **required skills**, **required parts**, **estimated duration**, **SLA due time**, **confidence scores**. | MUST |
| FR-2.3 | **Status lifecycle**: `New → Triaged → Assigned → Accepted → En-route → On-site → In-progress → Paused → Completed → Closed` (+ `Cancelled`, `Rescheduled`, `Escalated`). | MUST |
| FR-2.4 | Link WO to **assigned technician**, scheduled window, and route position. | MUST |
| FR-2.5 | Support **multi-visit / multi-day jobs** (parent WO with child visits). | SHOULD |
| FR-2.6 | Capture **completion data**: work performed, parts used, photos, signature, checklist results, time on site. | MUST |
| FR-2.7 | Support **work order templates** per job type (pre-filled skills/parts/checklist). | SHOULD |
| FR-2.8 | Full **audit trail** of status changes, assignments, and overrides. | MUST |

### 3.3 Technician Management Module

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-3.1 | Maintain **technician profile**: ID, name, contact, home base, employment type. | MUST |
| FR-3.2 | **Skills & proficiency** (skill + level 1–5 + years), and **certifications** (with expiry). | MUST |
| FR-3.3 | **Availability**: shift/working hours, breaks, time-off, current on/off-shift state. | MUST |
| FR-3.4 | **Live location** (GPS) and current status (idle/en-route/on-site). | MUST |
| FR-3.5 | **Van inventory**: parts currently stocked on the technician's vehicle. | SHOULD |
| FR-3.6 | **Performance score**: composite of FTFR, on-time %, CSAT, productivity, rework rate. | MUST |
| FR-3.7 | **Workload view**: today's assigned jobs, hours committed vs capacity. | MUST |
| FR-3.8 | Support **crews/teams** for multi-person jobs. | COULD |

### 3.4 Intelligent Dispatch Engine (the core)

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-4.1 | **Auto-assignment**: for a triaged WO, select the optimal technician and propose/commit assignment within the latency budget (see NFR). | MUST |
| FR-4.2 | **Multi-constraint optimization** across: skill match, distance/travel time (live traffic), priority, SLA deadline, technician workload/capacity, working hours & breaks, parts availability (van + depot), cost. | MUST |
| FR-4.3 | **Schedule optimization**: sequence each technician's route to minimize travel and maximize on-time completion. | MUST |
| FR-4.4 | **Dynamic re-assignment**: when conditions change (delay, traffic, emergency, sick leave, no-show), re-optimize affected jobs and propose changes. | MUST |
| FR-4.5 | **Conflict & risk detection**: flag double-bookings, SLA-at-risk jobs, overload, and skill gaps proactively. | MUST |
| FR-4.6 | **Assignment modes**: `Auto-commit` (fully autonomous), `Recommend` (human approves), and `Manual` (human assigns, AI advises). Configurable per WO type/priority. | MUST |
| FR-4.7 | **Explainability**: every assignment carries a structured rationale + a natural-language explanation, plus the top alternatives considered and why they lost. | MUST |
| FR-4.8 | **Override handling**: human can override any assignment; system records reason, adapts the rest of the schedule, and logs it as a learning signal. | MUST |
| FR-4.9 | **Emergency/priority override**: a critical WO can pre-empt in-progress schedules and trigger reroute. | MUST |
| FR-4.10 | **Continuous optimization loop**: re-evaluate the open schedule on a configurable cadence and on trigger events. | SHOULD |

### 3.5 AI Dispatcher Agent (NLP + reasoning)

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-5.1 | **NLU on intake**: parse free-text/voice complaint → intent, issue category, entities (asset, symptom, location). | MUST |
| FR-5.2 | **Issue classification** into a configurable taxonomy with confidence. | MUST |
| FR-5.3 | **Skill prediction**, **parts prediction**, **duration estimate**, **priority/urgency** from the parsed issue + history. | MUST |
| FR-5.4 | **Clarifying questions**: if confidence is low, ask the customer targeted follow-ups (conversational intake). | SHOULD |
| FR-5.5 | **Agentic tool-use**: the agent calls internal tools/APIs (search technicians, get traffic ETA, check parts, run optimizer) to decide. | MUST |
| FR-5.6 | **Guardrails**: the agent must not assign outside policy (e.g., uncertified tech to certified job); low-confidence cases route to a human. | MUST |

### 3.6 Generative AI Assistant (Explainability & Copilot)

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-6.1 | Answer **"Why was Technician X assigned?"** with a grounded, plain-language explanation. | MUST |
| FR-6.2 | Answer **operational questions** ("Which jobs are at SLA risk?", "Who's overloaded today?", "Summarize the morning") over live data. | SHOULD |
| FR-6.3 | **RAG-grounded**: explanations cite real data (skills, distances, success rates, SLAs) — no hallucinated facts. | MUST |
| FR-6.4 | **Technician copilot**: summarize a job, surface the asset's history, suggest likely fix + parts, draft the service report. | SHOULD |
| FR-6.5 | **Customer-facing NL**: generate friendly status/ETA/delay messages. | SHOULD |

### 3.7 Predictive AI (ML models)

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-7.1 | **Service-duration prediction** (regression) per job type/asset/tech. | MUST |
| FR-7.2 | **SLA-breach prediction**: probability a given WO/route breaches its SLA. | MUST |
| FR-7.3 | **Skill-requirement prediction** from issue text + asset. | MUST |
| FR-7.4 | **Failure / repeat-failure prediction** for proactive maintenance. | SHOULD |
| FR-7.5 | **Customer-sentiment prediction** from text/feedback. | SHOULD |
| FR-7.6 | **Technician performance scoring** (composite, updated from outcomes). | MUST |
| FR-7.7 | **Demand forecasting** (volume by region/skill/time) for capacity planning. | SHOULD |

### 3.8 Web Dashboard (Dispatcher & Service Manager)

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-8.1 | **Live operations board**: map + list of jobs and technicians, color-coded by status and SLA risk. | MUST |
| FR-8.2 | **Assignment queue**: new/triaged WOs with AI recommendation, confidence, and one-click accept/override. | MUST |
| FR-8.3 | **SLA risk panel**: jobs trending to breach, ranked, with recommended actions. | MUST |
| FR-8.4 | **Schedule/Gantt view** per technician with drag-to-reassign (triggers re-optimization). | SHOULD |
| FR-8.5 | **Explainability drawer**: click any assignment → see the "why" + alternatives. | MUST |
| FR-8.6 | **Analytics dashboard** (manager): utilization, FTFR, travel, SLA, CSAT, cost — with before/after. | MUST |
| FR-8.7 | **Conversational console**: ask the GenAI assistant questions about the operation. | SHOULD |

### 3.9 Technician Mobile Application

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-9.1 | **My jobs**: today's optimized job list with sequence, addresses, windows, priority. | MUST |
| FR-9.2 | **Accept / decline / start / pause / complete** job status updates. | MUST |
| FR-9.3 | **Turn-by-turn navigation** (deep-link to Google Maps) and live ETA share. | MUST |
| FR-9.4 | **Photo & document upload**, **digital signature**, **dynamic checklists** per job type. | MUST |
| FR-9.5 | **Service report** creation (AI-assisted draft from notes/photos). | SHOULD |
| FR-9.6 | **Parts**: view required parts, confirm van stock, **request parts**, mark used. | MUST |
| FR-9.7 | **Offline cache**: view assigned jobs and capture data offline; sync on reconnect. | SHOULD |
| FR-9.8 | **Push notifications** for new/changed assignments and emergencies. | MUST |

### 3.10 Notifications & Customer Experience

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-10.1 | **Customer intake**: web form / chat / (POC-mocked) phone & SMS channels. | MUST |
| FR-10.2 | **Confirmation + ETA** to customer on assignment. | MUST |
| FR-10.3 | **Live technician tracking** & dynamic ETA (Uber-style) for the customer. | MUST |
| FR-10.4 | **Proactive delay/disruption messages** (auto-generated, friendly). | MUST |
| FR-10.5 | **Self-service reschedule** by the customer (triggers re-optimization). | SHOULD |
| FR-10.6 | **Post-job feedback / rating** capture → feeds sentiment + performance scores. | MUST |
| FR-10.7 | Multi-channel delivery: in-app, SMS, email, WhatsApp (POC: in-app + simulated SMS/email). | SHOULD |

### 3.11 Integrations

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-11.1 | **Google Maps Platform**: geocoding, distance matrix, directions, live traffic. | MUST |
| FR-11.2 | **Weather API**: condition signals that affect duration/risk/safety. | SHOULD |
| FR-11.3 | **CRM** (Salesforce/Dynamics): customer + case sync. | COULD (mock in POC) |
| FR-11.4 | **ERP** (parts/inventory, work order financials). | COULD (mock in POC) |
| FR-11.5 | **IoT / telemetry** ingestion for proactive/predictive maintenance. | COULD (simulated in POC) |
| FR-11.6 | **Notification providers** (Twilio/SendGrid/WhatsApp). | SHOULD (simulated) |
| FR-11.7 | **Webhooks / events** for external systems to subscribe to WO lifecycle. | SHOULD |

### 3.12 Admin & Configuration

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-12.1 | **Vertical packs**: configure skill taxonomy, SLA templates, parts catalog, checklists, priority rules. | MUST |
| FR-12.2 | **Optimization weights**: tune the cost function (travel vs SLA vs balance vs cost). | MUST |
| FR-12.3 | **Roles & permissions** (RBAC) for each persona. | MUST |
| FR-12.4 | **Autonomy policy**: which WO types auto-commit vs require approval. | MUST |
| FR-12.5 | **Audit & model logs**: view AI decisions, overrides, and model versions. | SHOULD |

---

## 4. Non-Functional Requirements (NFR)

| Category | ID | Requirement / Target |
|----------|----|----------------------|
| **Performance** | NFR-P1 | Auto-assignment decision (single WO) returns in **< 5 s p95** end-to-end (intake → assigned). |
| | NFR-P2 | Re-optimization of a region's open schedule (≤ 500 jobs) completes in **< 30 s**. |
| | NFR-P3 | Dashboard live updates within **2 s** of an event (WebSocket push). |
| | NFR-P4 | Explainability answer returns in **< 4 s p95**. |
| **Scalability** | NFR-S1 | Support **10,000+ technicians** and **100,000+ open WOs** per tenant (production target; POC sized to thousands). |
| | NFR-S2 | Horizontal scale of stateless services; optimizer scales by region/partition. |
| | NFR-S3 | Absorb **demand surges** (storm/outage) at 5× baseline intake without queue collapse. |
| **Availability** | NFR-A1 | **99.9%** uptime target for core dispatch services (production). Graceful degradation: if AI is unavailable, fall back to rules-based assignment + manual. |
| **Reliability** | NFR-R1 | No assignment lost on service crash (durable queue / event log). |
| | NFR-R2 | Idempotent assignment APIs; exactly-once status transitions. |
| **Security** | NFR-Sec1 | OAuth2/OIDC auth, JWT, RBAC; least-privilege per persona. |
| | NFR-Sec2 | Encryption **in transit (TLS 1.2+)** and **at rest (AES-256)**. |
| | NFR-Sec3 | PII handling: field-level encryption for sensitive customer/health data; data-residency configurable. |
| | NFR-Sec4 | Full **audit logging** of access and AI decisions. |
| | NFR-Sec5 | Prompt-injection & data-leakage guardrails on LLM inputs/outputs; no PII sent to LLM beyond what's needed; option for private/VPC model hosting. |
| **Privacy & Compliance** | NFR-C1 | GDPR/CCPA support (consent, deletion, export). Healthcare vertical: **HIPAA**-aligned handling. |
| **Explainability/Trust** | NFR-X1 | 100% of AI assignments must produce a stored, retrievable rationale. |
| | NFR-X2 | Model decisions traceable to inputs + model version (reproducibility). |
| **Usability** | NFR-U1 | Dispatcher can accept an AI recommendation in **1 click**; override in **≤ 3**. |
| | NFR-U2 | Mobile app usable one-handed; key actions ≤ 2 taps. |
| | NFR-U3 | WCAG 2.1 AA accessibility for web. |
| **Maintainability** | NFR-M1 | Microservices, documented OpenAPI contracts, CI/CD, IaC. |
| | NFR-M2 | ML models versioned & monitored for drift; retraining pipeline. |
| **Observability** | NFR-O1 | Centralized logs/metrics/traces; AI decision telemetry; alerting on SLA-risk spikes. |
| **Internationalization** | NFR-I1 | Multi-language intake & messaging; multi-timezone; locale-aware units. |
| **Cost** | NFR-Cost1 | LLM usage controlled via caching, small-model routing for cheap tasks, and token budgets. |

---

## 5. Assumptions & Dependencies

- Customers can provide (or we can seed) **historical work-order data** to train POC models; POC ships with realistic synthetic data.
- **Google Maps Platform** API key available for traffic/ETA.
- LLM access (Claude / GPT) available; POC defaults to the latest Claude models for agent + explainability.
- Technicians carry **GPS-enabled mobile devices**.

---

## 6. Release Plan (POC → GA, high level)

| Milestone | Content |
|-----------|---------|
| **POC (this package)** | Core loop on seeded data, 3 verticals, demoable end-to-end. See [10-POC-Implementation-Plan.md](10-POC-Implementation-Plan.md). |
| **Pilot** | 1 real customer, 1 region, live data, integrations to CRM + maps, human-in-loop mode. |
| **GA v1** | Multi-tenant, full mobile offline, ERP/CRM connectors, autonomy policies, SOC2. |
| **v2+** | Digital twin, IoT predictive, AR assist, voice copilot (see [14-Future-Roadmap.md](14-Future-Roadmap.md)). |

---

## 7. Open Questions / Risks

| # | Item | Mitigation |
|---|------|------------|
| 1 | Will dispatchers trust autonomous assignment? | Start in **Recommend** mode; explainability + track record builds trust; gradual autonomy. |
| 2 | Data quality for ML (sparse history)? | Cold-start with rules + heuristics; improve as data accrues; transfer-learn across tenants where allowed. |
| 3 | LLM cost & latency at scale? | Model routing, caching, structured outputs, async for non-blocking explanations. |
| 4 | Union/labor rules on assignment? | Configurable constraints (seniority, jurisdiction, max load) in the optimizer. |
| 5 | Map/traffic API cost? | Batch distance-matrix calls; cache; region partitioning. |

---

*Next: [03 · System Architecture →](03-System-Architecture.md)*
