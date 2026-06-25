# 03 — Mermaid Diagrams for Excalidraw

**FieldMind — Field Service Optimization & AI Dispatch (Telecom)**
Drop‑in Mermaid for the product feature map and the user flow on every screen of the POC.

---

## How to use these in Excalidraw

In Excalidraw, open the command menu and choose **"Mermaid to Excalidraw"** (or the Mermaid option in the toolbar), then paste one fenced block at a time.

What converts to **editable shapes** vs an **embedded image**:

- ✅ **Flowcharts** and ✅ **sequence diagrams** (and class diagrams) become fully editable Excalidraw elements — you can move, restyle, and relabel every box and arrow. **All the feature and per‑screen flows below are flowcharts**, so they're fully editable.
- 🖼️ **State diagrams** and **ER diagrams** are rendered as an embedded image (still usable, just not individually editable). Those are the last two diagrams here.

**If a block ever fails to import,** the cause is almost always a special character in a label. These diagrams avoid `/`, `(`, `)`, and `:` inside labels for that reason — if you edit them, keep punctuation out of node text and use " - " instead.

Paste **one diagram at a time** (don't paste the whole file).

---

## 1. Product feature map

The full POC feature set, grouped by component.

```mermaid
flowchart TD
  ROOT["FieldMind POC features"]

  ROOT --> PLT["Platform-wide"]
  ROOT --> AG1["Agent 1 - Work Order Understanding"]
  ROOT --> AG2["Agent 2 - Intelligent Dispatch"]
  ROOT --> AG3["Agent 3 - Dynamic Rescheduling"]
  ROOT --> NOC["NOC alarm correlation"]
  ROOT --> PWA["Technician PWA"]

  PLT --> PLT1["Multi-channel intake"]
  PLT --> PLT2["Decision audit log"]
  PLT --> PLT3["KPIs and truck-roll cost saved"]
  PLT --> PLT4["Role-based access"]
  PLT --> PLT5["Outcomes capture and learning loop"]
  PLT --> PLT6["UTC time handling and idempotency"]

  AG1 --> A1a["Multilingual extraction"]
  AG1 --> A1b["Issue type and priority"]
  AG1 --> A1c["Skills, duration, parts"]
  AG1 --> A1d["Network impact estimate"]
  AG1 --> A1e["Per-field confidence"]
  AG1 --> A1f["Routing - auto, review, triage"]

  AG2 --> A2a["Feasibility filter"]
  AG2 --> A2b["Multi-objective scoring"]
  AG2 --> A2c["Solver ranking"]
  AG2 --> A2d["Grounded explanation"]
  AG2 --> A2e["Slot lock"]

  AG3 --> A3a["Disruption detection"]
  AG3 --> A3b["SLA breach surfacing"]
  AG3 --> A3c["Re-optimize affected slice"]
  AG3 --> A3d["Three trade-off options"]

  NOC --> N1["Alarm and geography correlation"]
  NOC --> N2["Parent incident grouping"]
  NOC --> N3["Major incident flag"]

  PWA --> W1["Accept or decline"]
  PWA --> W2["Status and GPS updates"]
  PWA --> W3["Outcome capture"]
```

---

## 2. End-to-end user flow ("Fiber Outage Day")

The whole demo journey across screens and agents.

```mermaid
flowchart TD
  ST["Start - morning intake"]
  ING["Work orders ingested across channels and languages"]
  UND["Agent 1 understands each order"]
  ROUTE{"Routing decision"}
  AUTO["Auto-proceed to dispatch"]
  REV["Dispatcher reviews in console"]
  TRI["Human triage - manual entry"]
  CONF["Dispatcher confirms understanding"]
  DISP["Agent 2 - filter, score, rank"]
  EXPL["Claude explains top pick"]
  ASSIGN["Dispatcher confirms assignment and slot locked"]
  NOTIFY["Technician notified on PWA"]
  ACC{"Technician response"}
  ACCEPT["Accepted and en route"]
  DECLINE["Declined"]
  EMG["Midday P1 fiber cut arrives"]
  CORR["Alarm correlation - six alarms to one incident"]
  MAJOR["Major incident flagged"]
  RESCH["Agent 3 re-optimizes affected slice"]
  OPTS["Three options - SLA, travel, balanced"]
  PICK["Dispatcher picks recommended option"]
  UPDATE["Board updates and re-notifies"]
  DONE["Jobs completed and outcomes captured"]
  METRICS["Metrics view - KPIs, cost saved, audit"]

  ST --> ING --> UND --> ROUTE
  ROUTE -->|high confidence| AUTO --> DISP
  ROUTE -->|mid confidence| REV --> CONF --> DISP
  ROUTE -->|low confidence| TRI --> CONF
  DISP --> EXPL --> ASSIGN --> NOTIFY --> ACC
  ACC -->|accept| ACCEPT
  ACC -->|decline| DECLINE --> RESCH
  EMG --> CORR --> MAJOR --> RESCH
  RESCH --> OPTS --> PICK --> UPDATE --> NOTIFY
  ACCEPT --> DONE --> METRICS
```

---

## 3. Per-screen user flows

One flowchart per screen — what the user does on that screen and where it leads.

### 3.1 Login and app shell

```mermaid
flowchart TD
  L1["Open FieldMind"]
  L2{"Authenticated"}
  L3["Login with email and password"]
  L4{"Role"}
  L5["Dispatcher dashboard shell"]
  L6["Technician PWA home"]
  L7["Nav - Queue, Board, Metrics"]

  L1 --> L2
  L2 -->|no| L3 --> L4
  L2 -->|yes| L4
  L4 -->|dispatcher or admin| L5 --> L7
  L4 -->|technician| L6
```

### 3.2 Screen - Work Order Queue (dispatcher landing)

```mermaid
flowchart TD
  Q1["Queue loads with all work orders"]
  Q2["Each row - ID, priority, channel, confidence, routing, SLA timer"]
  Q3["Dispatcher filters and sorts"]
  Q4{"Open a row"}
  Q5["Auto rows already dispatched - view only"]
  Q6["Review or triage rows need attention"]
  Q7["Open Agent 1 review console"]

  Q1 --> Q2 --> Q3 --> Q4
  Q4 -->|auto| Q5
  Q4 -->|review or triage| Q6 --> Q7
```

### 3.3 Screen - Agent 1 Review Console

```mermaid
flowchart TD
  R1["Console opens for the selected order"]
  R2["Left pane - raw ticket, CRM context, 30-day history"]
  R3["Right pane - extracted fields with confidence chips"]
  R4["Chips - green high, amber mid, red low"]
  R5["Dispatcher checks flagged fields"]
  R6{"Fields correct"}
  R7["Edit field and capture as training signal"]
  R8["Confirm and dispatch"]
  R9["Structured object handed to Agent 2"]

  R1 --> R2
  R1 --> R3 --> R4 --> R5 --> R6
  R6 -->|yes| R8
  R6 -->|no| R7 --> R8
  R8 --> R9
```

### 3.4 Screen - Agent 2 Dispatch Console

```mermaid
flowchart TD
  D1["Console opens with the structured work order"]
  D2["Feasibility line - four of eleven eligible"]
  D3["Ranked technicians with sub-scores"]
  D4["Sub-scores - travel, SLA risk, criticality, load, FTF"]
  D5["Claude explanation for the top pick"]
  D6{"Accept recommendation"}
  D7["Override and choose another eligible tech"]
  D8["Confirm assignment"]
  D9["Technician slot locked"]
  D10["Notify technician PWA"]

  D1 --> D2 --> D3 --> D4 --> D5 --> D6
  D6 -->|yes| D8
  D6 -->|no| D7 --> D8
  D8 --> D9 --> D10
```

### 3.5 Screen - Agent 3 Reschedule Board

```mermaid
flowchart TD
  B1["Board shows the live schedule by technician"]
  B2["Disruption injected - emergency block in red"]
  B3["Agent 3 re-optimizes the affected slice"]
  B4["Three options panel"]
  B5["Option A - minimize SLA risk - recommended"]
  B6["Option B - minimize travel"]
  B7["Option C - balanced"]
  B8{"Dispatcher selects an option"}
  B9["Apply the selected plan"]
  B10["Board updates and re-notifies techs"]

  B1 --> B2 --> B3 --> B4
  B4 --> B5
  B4 --> B6
  B4 --> B7
  B5 --> B8
  B6 --> B8
  B7 --> B8
  B8 --> B9 --> B10
```

### 3.6 Screen - Metrics and KPI Dashboard

```mermaid
flowchart TD
  M1["Metrics view loads"]
  M2["Before versus after KPIs"]
  M3["SLA compliance, utilization, first-time-fix"]
  M4["Dispatch time and travel index"]
  M5["Headline - truck-roll cost saved per month"]
  M6["Decision audit trail list"]
  M7{"Open an audit entry"}
  M8["Replay decision - inputs, scores, operator action"]

  M1 --> M2 --> M3
  M2 --> M4
  M1 --> M5
  M1 --> M6 --> M7
  M7 -->|yes| M8
```

### 3.7 Screen - Technician PWA

```mermaid
flowchart TD
  T1["PWA home with assigned jobs"]
  T2["Open a proposed job"]
  T3["See details, location, parts, SLA"]
  T4{"Accept or decline"}
  T5["Decline with reason captured"]
  T6["Disruption event sent to Agent 3"]
  T7["Accept and set status en route"]
  T8["Arrive and set status on site"]
  T9["Finish and set status completed"]
  T10["Capture outcome - FTF, duration, rating"]

  T1 --> T2 --> T3 --> T4
  T4 -->|decline| T5 --> T6
  T4 -->|accept| T7 --> T8 --> T9 --> T10
```

---

## 4. Sequence diagrams (system behaviour)

These show how the pieces talk over time. They convert to editable shapes in Excalidraw.

### 4.1 Agent 1 - understanding pipeline

```mermaid
sequenceDiagram
  participant WO as Work order
  participant ING as Ingestion and normalize
  participant RAG as Vector store RAG
  participant LLM as Claude Sonnet 4.6
  participant RULE as Rules and SLA mapping
  participant CONF as Confidence and guardrail
  participant DISP as Dispatcher console

  WO->>ING: raw text, channel, language
  ING->>ING: normalize, detect language, strip PII
  ING->>RAG: fetch similar resolved tickets
  RAG-->>ING: history, parts used, durations
  ING->>LLM: structured extraction request with context
  LLM-->>ING: issue, cause, skills, duration, parts as JSON
  ING->>RULE: reconcile priority and SLA
  RULE-->>ING: deterministic SLA target and overrides
  ING->>CONF: per-field confidence and completeness
  CONF-->>DISP: understanding object and routing decision
```

### 4.2 Agent 2 - dispatch decision

```mermaid
sequenceDiagram
  participant DISP as Dispatcher console
  participant API as FastAPI
  participant FIL as Feasibility filter
  participant MAP as Maps or haversine
  participant SCO as Scoring
  participant SOL as Hungarian solver
  participant LLM as Claude
  participant DB as PostgreSQL

  DISP->>API: confirm work order
  API->>FIL: candidate technicians
  FIL-->>API: eligible only, four of eleven
  API->>MAP: travel times for eligible
  MAP-->>API: ETAs
  API->>SCO: compute sub-scores
  SCO->>SOL: cost matrix
  SOL-->>SCO: optimal assignment
  SCO-->>API: ranked list with scores and margin
  API->>LLM: explain top pick from real scores
  LLM-->>API: plain language reason
  API->>DB: write assignment, lock slot, audit
  API-->>DISP: ranked techs and explanation
```

### 4.3 Agent 3 - disruption to reschedule

```mermaid
sequenceDiagram
  participant FIELD as Technician PWA
  participant BUS as Event bus Redis pub-sub
  participant MON as Disruption monitor
  participant OPT as Optimizer shared engine
  participant LLM as Claude
  participant DISP as Dispatcher board

  FIELD->>BUS: decline or delay or GPS update
  BUS->>MON: event
  MON->>MON: check SLA timers and thresholds
  MON->>OPT: re-optimize affected slice
  OPT-->>MON: three option plans
  MON->>LLM: narrate each option trade-off
  LLM-->>MON: explanations
  MON-->>DISP: three options, one recommended
  DISP->>OPT: apply selected option
  OPT-->>FIELD: re-notify affected technicians
```

---

## 5. Assignment state machine

The lifecycle the technician acceptance loop is built on. (Embeds as an image in Excalidraw.)

```mermaid
stateDiagram-v2
  [*] --> Proposed
  Proposed --> Notified: sent to technician
  Notified --> Accepted: technician accepts
  Notified --> Declined: technician declines
  Notified --> NoAck: timeout
  Declined --> Reassign: Agent 3 fires
  NoAck --> Reassign: Agent 3 fires
  Reassign --> Proposed: new candidate
  Accepted --> EnRoute: travelling
  EnRoute --> OnSite: arrived
  OnSite --> Completed: work done
  OnSite --> Overrun: exceeds estimate
  Overrun --> Reassign: if SLA at risk
  Completed --> [*]
```

---

## 6. Data model (core entities)

The relational backbone the POC seeds and runs on. (Embeds as an image in Excalidraw.)

```mermaid
erDiagram
  WORK_ORDER ||--|| UNDERSTANDING : has
  WORK_ORDER ||--o{ ASSIGNMENT : receives
  TECHNICIAN ||--o{ ASSIGNMENT : fulfills
  TECHNICIAN }o--o{ SKILL : holds
  WORK_ORDER }o--|| CUSTOMER : "raised by"
  CUSTOMER ||--|| TIER : "has"
  WORK_ORDER }o--o{ PART : "needs"
  TECHNICIAN ||--o{ VAN_STOCK : carries
  PART ||--o{ VAN_STOCK : "stocked as"
  ASSIGNMENT ||--o| OUTCOME : produces
  ASSIGNMENT ||--o{ AUDIT_LOG : logs
  SITE ||--o{ WORK_ORDER : "located at"
  SITE ||--o{ ALARM : emits
  ALARM }o--o| INCIDENT : "grouped into"
  WORK_ORDER }o--o| INCIDENT : "linked to"

  WORK_ORDER {
    string work_order_id
    string source_channel
    string language
    string status
    datetime created_utc
  }
  UNDERSTANDING {
    string issue_type
    string priority
    int est_duration_min
    float overall_confidence
    string routing_decision
  }
  TECHNICIAN {
    string technician_id
    string home_zone
    string shift
    float current_load
  }
  ASSIGNMENT {
    string assignment_id
    string state
    datetime proposed_utc
    float confidence
  }
  OUTCOME {
    bool first_time_fix
    int actual_duration_min
    bool sla_met
    int rating
  }
  INCIDENT {
    string incident_id
    bool major_incident
    int alarm_count
  }
```

---

## 7. Suggested order for the deck

For a client walkthrough, present them in this sequence: **feature map (§1)** to set scope, **end‑to‑end flow (§2)** to tell the story, then the **per‑screen flows (§3)** as you demo each screen, with the **sequence diagrams (§4)** held in reserve for the technical audience. The **state machine (§5)** and **data model (§6)** belong in an appendix for the engineering review.
