# 09 · Workflows & Sequence Diagrams

**Product:** FieldMind AI. This document gives the end-to-end **process flows** and **sequence diagrams** for the platform's key journeys, plus the **work-order state machine**.

---

## 1. Master Workflow — Request to Resolution to Learning

The canonical loop the whole product is built around (PRD §11):

```mermaid
flowchart TD
    A["1 · Customer raises issue<br/>(web/app/chat/phone/IoT)"] --> B["2 · AI understands problem<br/>(NLU + classify + entities)"]
    B --> C["3 · AI predicts requirements<br/>(skill, parts, duration) +<br/>determines priority & SLA"]
    C --> D["4 · AI searches available technicians<br/>(skill + availability + proximity)"]
    D --> E["5 · Optimization engine computes best match<br/>(constraints + weighted objective)"]
    E --> F{"6 · Autonomy policy +<br/>confidence check"}
    F -->|auto-commit| G["AI assigns technician"]
    F -->|needs approval| H["Dispatcher reviews<br/>(sees explanation)"]
    H -->|approve| G
    H -->|override| G2["Override (reason logged)"]
    G --> I["7 · Customer receives ETA<br/>+ live tracking"]
    G2 --> I
    I --> J["8 · Technician executes<br/>(navigate → on-site → fix →<br/>photos → checklist → report)"]
    J --> K["Job completed + closed"]
    K --> L["9 · AI collects feedback<br/>& learns (retrain, recalibrate,<br/>tune weights, add to RAG)"]
    L -. improves .-> C
    L -. improves .-> E
```

---

## 2. Work Order State Machine

```mermaid
stateDiagram-v2
    [*] --> New
    New --> Triaged: AI understands + classifies
    Triaged --> Assigned: AI/dispatcher assigns
    Triaged --> Escalated: low confidence / policy
    Assigned --> Accepted: tech accepts
    Assigned --> Reassigned: re-optimization
    Accepted --> EnRoute: tech departs
    EnRoute --> OnSite: tech arrives
    OnSite --> InProgress: work starts
    InProgress --> Paused: parts/break/blocker
    Paused --> InProgress: resume
    InProgress --> Completed: work done
    InProgress --> Rescheduled: needs follow-up visit
    Completed --> Closed: report + feedback
    Reassigned --> Accepted
    Rescheduled --> Assigned
    Assigned --> Cancelled: customer cancels
    Triaged --> Cancelled
    Escalated --> Assigned: human resolves
    Closed --> [*]
    Cancelled --> [*]
```

Each transition writes to `wo_status_history` with actor + reason (audit, FR-2.8).

---

## 3. Sequence — Intelligent Auto-Dispatch (happy path)

(Detailed in [03-System-Architecture.md](03-System-Architecture.md) §5; repeated here as the canonical reference.)

```mermaid
sequenceDiagram
    autonumber
    actor C as Customer
    participant API as API Gateway
    participant WO as Work Order Svc
    participant DO as Dispatch Orchestrator
    participant AG as AI Agent
    participant ML as ML Models
    participant TS as Technician Svc
    participant INV as Parts Svc
    participant MAP as Maps
    participant OPT as Optimizer
    participant RAG as Explainability
    participant NO as Notifications
    actor T as Technician

    C->>API: POST /requests (free text)
    API->>WO: create WO (New)
    WO-->>DO: event: wo.created
    DO->>AG: triage + decide(wo)
    AG->>ML: classify + predict(skill, parts, duration, SLA)
    ML-->>AG: structured requirements
    par gather facts in parallel
        AG->>TS: search_technicians()
        AG->>INV: check_parts()
        AG->>MAP: travel_matrix()
    end
    TS-->>AG: candidates
    INV-->>AG: parts availability
    MAP-->>AG: live ETAs
    AG->>OPT: optimize_assignment()
    OPT-->>AG: best + alternatives + objective
    AG->>RAG: explain(decision)
    RAG-->>AG: NL rationale
    AG-->>DO: assignment + rationale + confidence
    DO->>WO: commit (Assigned)
    DO->>NO: notify
    NO-->>T: push (new job)
    NO-->>C: ETA + track link
```

---

## 4. Sequence — Dynamic Re-Optimization on Disruption

```mermaid
sequenceDiagram
    autonumber
    participant GPS as Tech GPS / Event source
    participant BUS as Event Bus
    participant DET as Impact Detector
    participant DO as Dispatch Orchestrator
    participant OPT as Optimizer
    participant POL as Autonomy Policy
    participant NO as Notifications
    actor D as Dispatcher

    GPS->>BUS: location/traffic/no-show/sick event
    BUS->>DET: stream event
    DET->>DET: compute affected jobs + SLA risk
    alt no SLA impact
        DET-->>DO: monitor only
    else SLA at risk
        DET->>DO: trigger re-optimize(region)
        DO->>OPT: re-solve affected partition
        OPT-->>DO: proposed changes + impact
        DO->>POL: check autonomy policy
        alt auto-commit allowed
            DO->>NO: apply + notify affected parties
        else needs approval
            DO->>D: present proposal (with why)
            D-->>DO: approve / modify
            DO->>NO: apply + notify
        end
    end
```

---

## 5. Sequence — Explainability Query ("Why John?")

```mermaid
sequenceDiagram
    autonumber
    actor D as Dispatcher
    participant API as API Gateway
    participant RAG as Explainability Svc
    participant DB as Operational DB
    participant OPT as Optimizer log
    participant VEC as Vector DB
    participant LLM as LLM

    D->>API: GET /ai/explain/wo-2381  (or asks in console)
    API->>RAG: explain(wo-2381)
    RAG->>DB: assignment facts (distance, load, SLA, score)
    RAG->>OPT: objective breakdown + ranked alternatives
    RAG->>VEC: retrieve tech profile / similar cases
    RAG->>LLM: prompt(facts + objective + retrieved context)
    LLM-->>RAG: grounded explanation + citations
    RAG-->>D: "John: 3 km, has the ONT part, 95% FTFR…<br/>Maria was 12 min further & at 90% load."
```

---

## 6. Sequence — Technician Mobile Job Execution

```mermaid
sequenceDiagram
    autonumber
    actor T as Technician (mobile)
    participant API as API Gateway
    participant WO as Work Order Svc
    participant BUS as Event Bus
    participant NO as Notifications
    actor C as Customer
    participant AI as AI (report assist)

    T->>API: GET /technicians/me/jobs
    API-->>T: optimized job list
    T->>API: POST status=accepted
    T->>API: POST status=en_route (+location)
    API->>BUS: status events
    BUS->>NO: update customer ETA
    NO-->>C: live tracking
    T->>API: POST status=on_site
    T->>API: POST status=in_progress
    T->>API: POST attachments (photos)
    T->>API: POST report (ai_assist=true)
    API->>AI: draft report from notes/photos
    AI-->>API: draft narrative
    API-->>T: review draft
    T->>API: confirm + signature → status=completed
    API->>BUS: wo.completed
    BUS->>NO: request feedback
    NO-->>C: rate your service
```

---

## 7. Sequence — Emergency Pre-emption (P1 critical)

```mermaid
sequenceDiagram
    autonumber
    actor C as Caller (gas leak / hospital)
    participant API as API Gateway
    participant AG as AI Agent
    participant DO as Dispatch Orchestrator
    participant OPT as Optimizer
    participant NO as Notifications
    actor T1 as Nearest certified tech
    actor Tx as Techs losing their slot

    C->>API: emergency request
    API->>AG: triage
    AG->>AG: classify = P1 life-safety (guardrail: certified only)
    AG->>DO: critical assignment required (pre-empt)
    DO->>OPT: re-solve with P1 hard-pinned
    OPT-->>DO: T1 reassigned now; lower-pri jobs bumped
    DO->>NO: dispatch T1 + safety instructions to caller
    NO-->>T1: emergency push (reroute now)
    NO-->>C: safety steps + ETA
    NO-->>Tx: revised schedule + delay notices to their customers
```

---

## 8. Cross-functional (swimlane) — full customer journey

```mermaid
flowchart TD
    subgraph Customer
      c1[Report issue] --> c2[Get ETA + track] --> c3[Tech arrives] --> c4[Rate service]
    end
    subgraph AI/System
      a1[Understand + classify] --> a2[Predict needs + priority] --> a3[Optimize assignment] --> a4[Explain + notify] --> a5[Re-optimize as needed] --> a6[Learn from outcome]
    end
    subgraph Dispatcher
      d1[Monitor board] --> d2[Approve/override exceptions] --> d3[Handle escalations]
    end
    subgraph Technician
      t1[Receive job] --> t2[Navigate] --> t3[Execute + capture] --> t4[Submit report]
    end
    c1 --> a1
    a3 --> d2
    a4 --> t1
    a4 --> c2
    t3 --> c3
    t4 --> a6
    c4 --> a6
```

---

## 9. Decision logic — Autonomy & confidence gate

```mermaid
flowchart TD
    R["AI produces recommendation<br/>(tech + confidence)"] --> Q1{"Violates any<br/>hard constraint?"}
    Q1 -->|yes| ESC["Escalate to human<br/>(should never happen — optimizer enforces)"]
    Q1 -->|no| Q2{"Confidence ≥ threshold?"}
    Q2 -->|no| HR["Route to dispatcher queue<br/>(with recommendation)"]
    Q2 -->|yes| Q3{"WO type/priority<br/>set to auto-commit?"}
    Q3 -->|no| REC["Recommend mode:<br/>dispatcher 1-click approve"]
    Q3 -->|yes| AUTO["Auto-commit + notify"]
    HR --> DONE["Assigned"]
    REC --> DONE
    AUTO --> DONE
```

This is the safety backbone: hard constraints are mathematically enforced, low confidence escalates, and autonomy is configurable per the admin's policy (FR-12.4).

---

*Next: [10 · POC Implementation Plan →](10-POC-Implementation-Plan.md)*
