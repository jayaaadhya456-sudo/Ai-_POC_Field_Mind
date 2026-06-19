# 04 · AI Architecture

**Product:** FieldMind AI · **Scope:** The intelligence plane in depth — the agent, the ML models, the optimizer, and the RAG/explainability stack, plus how they cooperate.

---

## 1. Philosophy: the right tool for each kind of "thinking"

A naive design throws everything at one LLM. That fails: LLMs are excellent at **language and judgment** but poor and expensive at **combinatorial optimization** and **calibrated numeric prediction**. FieldMind AI uses a **hybrid, multi-model** design:

| Kind of reasoning | Best tool | In FieldMind |
|-------------------|-----------|--------------|
| Understand messy human language | **LLM (NLU)** | AI Dispatcher Agent parses the complaint |
| Calibrated numeric prediction | **ML models** | Duration, SLA-breach, demand, sentiment |
| Combinatorial optimization under constraints | **OR solver** | OR-Tools assignment + routing |
| Grounded explanation & Q&A | **LLM + RAG** | Explainability assistant |
| Orchestration / tool-use / judgment | **LLM agent** | The agent ties it all together |

The agent is the **conductor**; the optimizer and ML models are **instruments**.

```mermaid
flowchart LR
    IN["Service request<br/>(text / voice)"] --> AGENT
    subgraph AGENT["AI Dispatcher Agent (LLM + tool-use)"]
        direction TB
        NLU["NLU: intent + classify + entities"]
        PLAN["Plan: what do I need to decide?"]
        TOOLS["Tool calls"]
    end
    AGENT --> ML["ML Models<br/>(skill, duration, SLA, parts)"]
    AGENT --> SRCH["Tech search<br/>(geo + skills + availability)"]
    AGENT --> PARTS["Parts check"]
    AGENT --> MAPS["Maps: live ETA matrix"]
    AGENT --> OPT["OR-Tools Optimizer"]
    OPT --> DEC["Decision: best tech +<br/>alternatives + objective"]
    DEC --> RAG["RAG Explainability"]
    RAG --> OUT["Assignment + plain-language 'why' + confidence"]
```

---

## 2. The AI Dispatcher Agent

### 2.1 What it is
An **LLM-based autonomous agent** (built with LangChain, powered by the latest Claude model by default) that behaves like an expert human dispatcher. It receives a work order, reasons about it, calls tools to gather facts and run computations, and returns a decision with a rationale and a confidence score.

### 2.2 Responsibilities (mapped to PRD FR-5.x)
1. Analyze the incoming request (NLU).
2. Classify the issue type (taxonomy).
3. Predict required skill, parts, and duration (via ML tools).
4. Determine urgency/priority and SLA due time.
5. Find candidate technicians (skill + availability + proximity).
6. Weigh expertise, workload, travel, traffic, parts, working hours.
7. Invoke the optimizer for the globally best assignment.
8. Produce an explanation and confidence.
9. Apply guardrails; escalate low-confidence/edge cases to a human.

### 2.3 Agent tool catalog
The agent is given a set of **tools** (functions) it can call. This is the key to grounded, reliable behavior — the agent doesn't *guess* technician locations, it *looks them up*.

| Tool | Input | Output |
|------|-------|--------|
| `classify_issue(text)` | complaint text | category, sub-type, entities, confidence |
| `predict_requirements(category, asset, history)` | issue + asset | required skills, parts, duration estimate |
| `predict_priority(customer, contract, issue)` | context | priority, SLA due time |
| `search_technicians(skills, geo, time_window)` | constraints | candidate list w/ location, skills, load, score |
| `check_parts(parts, geo)` | parts list | availability per candidate (van/depot) |
| `travel_matrix(origins, destinations)` | coords | live-traffic travel times/ETAs |
| `optimize_assignment(jobs, techs, constraints, weights)` | problem | optimal assignment + alternatives + objective |
| `get_customer_360(customer_id)` | id | profile, history, contract, sentiment |
| `commit_assignment(wo_id, tech_id, rationale)` | decision | persisted assignment |
| `request_human_review(wo_id, reason)` | escalation | routes to dispatcher queue |

### 2.4 Agent control loop (ReAct-style)

```mermaid
flowchart TD
    A["Receive WO"] --> B["Reason: what's the issue & what do I need?"]
    B --> C["Act: call classify_issue + predict_requirements"]
    C --> D["Reason: who can do this, where, when?"]
    D --> E["Act: search_technicians + check_parts + travel_matrix"]
    E --> F["Reason: which is globally optimal?"]
    F --> G["Act: optimize_assignment"]
    G --> H{"Confidence ≥ threshold<br/>AND within policy?"}
    H -->|yes| I["Act: commit_assignment + explain"]
    H -->|no| J["Act: request_human_review (with recommendation)"]
```

### 2.5 Guardrails (PRD FR-5.6, NFR-Sec5)
- **Policy constraints are enforced by the optimizer, not the LLM** — e.g., "uncertified tech can never be assigned to a certified job" is a hard constraint, so the LLM cannot violate it.
- **Confidence gating:** below a threshold → human review with the AI's recommendation attached.
- **PII minimization:** only the fields needed for reasoning are sent to the LLM; sensitive verticals (healthcare) can route to a private/VPC-hosted model.
- **Output validation:** the agent returns **structured output** (JSON) validated against a schema before commit.
- **No silent failure:** any tool error escalates to human review rather than guessing.

---

## 3. Predictive ML Models

POC-grade models trained on seeded/synthetic-but-realistic data; production retrains on tenant history. All served by the **ML Model Service** behind simple REST endpoints (see [06-API-Design.md](06-API-Design.md)).

| Model | Type | Inputs (features) | Output | Algo (POC) |
|-------|------|-------------------|--------|------------|
| **Service-duration** | Regression | job type, asset model, parts, tech skill level, site type, time of day, weather | minutes (with interval) | XGBoost Regressor |
| **SLA-breach** | Classification | priority, SLA window, queue depth, travel ETA, parts availability, tech load | breach probability | XGBoost / LogReg |
| **Skill-requirement** | Multi-label classification | issue text embedding, asset type, symptom entities | required skill(s) | Text-embeddings + classifier |
| **Parts-prediction** | Multi-label | issue category, asset, symptom, history | likely parts list | Gradient boosting / assoc. rules |
| **Failure / repeat-failure** | Classification | asset age, last service, usage/IoT, prior failures | failure-soon probability | XGBoost |
| **Customer-sentiment** | Classification/Regression | feedback text, message text | sentiment score | Transformer/embeddings + head |
| **Technician-performance** | Composite score | FTFR, on-time %, CSAT, rework rate, productivity | 0–100 score | Weighted model + calibration |
| **Demand-forecast** | Time series | historical volume by region/skill, seasonality, weather, events | volume by region/skill/horizon | Gradient boosting / Prophet-style |

### 3.1 Feature store & training
- A lightweight **feature pipeline** materializes features from PostgreSQL into training tables.
- **Versioned models** (model registry); each prediction logs the model version for traceability (NFR-X2).
- **Drift monitoring**: compare live prediction distributions vs training; alert + trigger retraining.
- **Cold start**: when history is sparse, models fall back to **heuristics/rules** (e.g., default durations per job type), improving as data accrues.

### 3.2 Why XGBoost / scikit-learn for the POC
Tabular field-service data is exactly where gradient-boosted trees shine: strong accuracy, fast training, interpretable feature importances (useful for explanations), and cheap to serve. No GPU required for POC.

---

## 4. The Optimization Engine (Google OR-Tools)

### 4.1 The problem
At any moment we have a set of **open jobs** and a set of **technicians**, and we must produce an **assignment + route sequence** that minimizes a cost while respecting hard constraints. This is a combination of the **Assignment Problem** and the **Vehicle Routing Problem with Time Windows (VRPTW)**.

### 4.2 Formulation

**Decision:** assign each job *j* to a technician *t*, and order each technician's jobs into a route.

**Hard constraints (must hold):**
- **Skill/cert match** — tech must have required skill at required level + valid certification.
- **Time windows** — job within the customer's allowed window and the SLA due time.
- **Working hours & breaks** — within the tech's shift; respect mandated breaks.
- **Capacity** — daily hours/job cap per tech not exceeded.
- **Parts** — required parts available (van now, or depot pickup feasible within window).
- **Geography/jurisdiction** — tech allowed to operate in the zone.

**Soft objectives (minimize weighted sum):**

```
minimize  W_travel   · total_travel_time
        + W_sla      · sum(SLA_risk_penalty per job)
        + W_priority · sum(priority_weighted_delay)
        + W_balance  · workload_imbalance
        + W_cost     · (overtime + fuel + contractor cost)
        + W_skill    · skill_mismatch_penalty   // prefer best-fit, not over-qualified
        + W_continuity · customer_continuity_penalty // prefer same tech for repeat/asset
```

Weights `W_*` are **configurable per tenant/vertical** (PRD FR-12.2) — a utility may weight SLA/safety very high; a logistics firm may weight travel/cost.

### 4.3 How OR-Tools is used
- **CP-SAT solver** for the assignment + scheduling with hard constraints and the weighted objective.
- **Routing library (VRPTW)** for sequencing each technician's day with live travel times from the Maps distance matrix.
- **Real-time mode:** for a single new job, solve a small incremental problem (insert into existing routes) for sub-second response; for periodic re-optimization, solve the regional batch.
- **Partitioning:** large fleets are partitioned by geography/region so each solve stays fast (NFR-P2). Time-boxed solves return the best-found solution within the latency budget.

### 4.4 Output
The optimizer returns:
- The **chosen assignment** per job.
- The **objective breakdown** (how much each term contributed) — fuel for explanations.
- The **top-N alternatives** and why they scored worse — fuel for "why not someone else?"

```mermaid
flowchart LR
    J["Jobs + requirements"] --> S["OR-Tools CP-SAT / VRPTW"]
    T["Technicians + state"] --> S
    H["Hard constraints"] --> S
    W["Objective weights"] --> S
    M["Live travel matrix"] --> S
    S --> R["Assignment + route<br/>+ objective breakdown<br/>+ ranked alternatives"]
```

---

## 5. RAG + Explainability Stack

### 5.1 Why RAG
Explanations and operational answers must reference **real, current facts** about *this* operation — a technician's actual experience, the actual distance, the actual SLA, the actual success rate. RAG (Retrieval-Augmented Generation) grounds the LLM in retrieved data so it states facts, not guesses (PRD FR-6.3, NFR-X1).

### 5.2 What goes in the Vector DB
Embeddable, semi-static knowledge:
- Technician profiles & skill narratives, certifications, notable history.
- Asset/equipment manuals, troubleshooting guides, known-issue notes.
- SLA/contract terms and policy documents.
- Historical resolved cases ("how was a similar issue fixed?").
- FAQ / runbooks for dispatchers.

Live, structured facts (distances, current load, today's schedule, the optimizer's objective breakdown) are passed **directly** as context — not retrieved from the vector store — because they're computed fresh.

### 5.3 Explanation generation flow

```mermaid
sequenceDiagram
    autonumber
    participant U as Dispatcher/Customer
    participant RAG as Explainability Service
    participant VEC as Vector DB
    participant DB as Operational DB
    participant OPT as Optimizer output
    participant LLM as LLM

    U->>RAG: "Why was Technician John assigned to WO-2381?"
    RAG->>DB: Fetch assignment facts (tech, distance, load, SLA)
    RAG->>OPT: Fetch objective breakdown + alternatives
    RAG->>VEC: Retrieve tech profile / similar-case context
    RAG->>LLM: Prompt = facts + objective + retrieved context + question
    LLM-->>RAG: Grounded explanation (cites real numbers)
    RAG-->>U: "John was selected because he has 5 yrs fiber-repair experience,<br/>is 3 km away (~9 min in current traffic), carries the ONT part,<br/>and has a 95% first-time-fix rate on this issue. The next best,<br/>Maria, was 12 min further and already at 90% of her daily load."
```

### 5.4 The Generative AI Assistant (Copilot)
Same stack, broader surface (PRD FR-6.x):
- **Dispatcher:** "Which jobs are at SLA risk this afternoon?" · "Summarize the morning shift." · "Rebalance the south region."
- **Technician:** "What's the history on this AC unit?" · "Draft my service report from these notes/photos."
- **Customer:** auto-generated friendly status/ETA/delay messages (PRD FR-6.5).
- **Manager:** "Why did utilization dip in Zone 4 last week?"

---

## 6. The Learning Loop

FieldMind AI improves continuously from outcomes (PRD workflow step 9).

```mermaid
flowchart LR
    A["Assignment decisions"] --> B["Outcomes captured<br/>(on-time? fixed first time?<br/>actual duration? CSAT?<br/>override? why?)"]
    B --> C["Learning signals store"]
    C --> D1["Retrain ML models<br/>(duration, SLA, skill, parts)"]
    C --> D2["Recalibrate performance scores"]
    C --> D3["Tune optimizer weights<br/>(suggested)"]
    C --> D4["Add resolved cases to RAG corpus"]
    D1 --> A
    D2 --> A
    D3 --> A
    D4 --> A
```

- **Overrides are gold:** every time a human overrides the AI, the reason is captured and analyzed for systematic gaps (a missing constraint, a mis-weighted objective, a data error).
- **Counterfactuals:** the system can compare predicted vs actual (e.g., predicted 75 min, actual 95 min) to improve estimates.

---

## 7. Model Governance, Safety & Cost

| Concern | Approach |
|---------|----------|
| **Explainability** | Every AI assignment stores a structured rationale + NL explanation; ML predictions log feature importances; optimizer logs objective breakdown. |
| **Reproducibility** | Inputs + model versions + prompt versions logged per decision. |
| **Bias/fairness** | Monitor assignment distribution across technicians (avoid systematic favoritism/overload); workload-balance objective counteracts star-tech overload. |
| **Hallucination control** | RAG grounding + structured outputs + "facts come from tools, not the model." |
| **Prompt-injection** | Sanitize customer free-text before it enters agent prompts; treat customer text as data, not instructions. |
| **Privacy** | PII minimization; private model hosting option; field-level encryption. |
| **LLM cost** | Route cheap tasks (classification) to small models; cache embeddings & frequent explanations; async non-blocking explanations; token budgets. |
| **Latency** | Parallel tool calls (search + parts + maps concurrently); incremental optimization for single jobs; pre-computed travel matrices. |

---

## 8. Model Selection Summary

| Need | Choice (POC default) | Notes |
|------|----------------------|-------|
| Agent reasoning + tool-use | **Claude (latest, e.g. Opus-class)** | Strong agentic tool-calling + reasoning; structured outputs |
| Cheap classification / routing | Small/fast Claude (Haiku-class) or local classifier | Cost & latency control |
| Embeddings | A modern embeddings model | For RAG + skill/issue similarity |
| Tabular prediction | **XGBoost / scikit-learn** | Best fit for tabular, fast, interpretable |
| Optimization | **Google OR-Tools (CP-SAT + Routing)** | Proven for assignment + VRPTW |
| Vector store | **Chroma** (POC) / Pinecone (prod) | RAG retrieval |

> The platform is **model-agnostic by design** — the agent and explainability layers can use Claude or GPT; the abstraction lives behind the agent service so models can be swapped or run privately per tenant.

---

*Next: [05 · Database Design →](05-Database-Design.md)*
