# 08 · User Personas & User Stories

**Product:** FieldMind AI. Personas drive the UX; user stories drive the backlog. Stories use the form *"As a … I want … so that …"* with acceptance criteria, and map back to PRD requirement IDs (`FR-x.y`).

---

## 1. Personas

### 1.1 Priya Sharma — **The Customer** (residential) / Operations Manager (B2B)
| | |
|---|---|
| **Role** | The person whose problem needs fixing |
| **Context** | Internet/AC/appliance is down; busy; just wants it resolved with minimal hassle |
| **Goals** | Fast resolution · know *exactly* when someone arrives · not repeat the story 5 times · trust it'll be fixed first time |
| **Frustrations** | "Between 8 and 5" windows · no updates · wrong/under-skilled tech · repeat visits |
| **Tech comfort** | High — expects Uber/Amazon-grade tracking |
| **Capabilities needed** | Create request · track technician live · get ETA · self-reschedule · rate service |
| **Success looks like** | "I reported it at 9, knew a tech was coming at 10:45, watched him approach, and it was fixed by 11." |

### 1.2 Marcus Chen — **The Dispatcher**
| | |
|---|---|
| **Role** | Owns the live board; the human in the loop |
| **Context** | Manages dozens of techs and a flood of jobs; phone always ringing; juggles SLAs |
| **Goals** | Keep the board green · meet SLAs · handle exceptions fast · not micromanage every job |
| **Frustrations** | Manual reshuffling on every disruption · gut-feel decisions · firefighting · being the single point of failure |
| **Tech comfort** | Medium-high; power user of the dashboard |
| **Capabilities needed** | Monitor live dashboard · review/accept AI recs · override with reason · see SLA risks · manage workforce |
| **Success looks like** | "The AI handles the routine 80%. I focus on the 20% that needs judgment — and I can see *why* it chose what it chose." |
| **Trust note** | Skeptical at first; explainability + track record converts skepticism into trust. |

### 1.3 Dave Rodriguez — **The Field Technician**
| | |
|---|---|
| **Role** | Does the actual work, in the field, all day |
| **Context** | Driving between jobs; hands dirty; sometimes no signal; paid for "wrench time" not paperwork |
| **Goals** | A sensible route · the right info + parts before arrival · less admin · finish on time |
| **Frustrations** | Backtracking across town · arriving without the right part/skill info · clunky paperwork · last-minute changes with no context |
| **Tech comfort** | Medium; mobile-first; one-handed use |
| **Capabilities needed** | View assigned jobs · navigate · update status · upload photos · digital signature · checklists · create reports · request parts |
| **Success looks like** | "My day is planned for me, I show up prepared, the app does my paperwork, and I get home on time." |

### 1.4 Elena Petrova — **The Service Manager**
| | |
|---|---|
| **Role** | Accountable for SLAs, cost, and team performance |
| **Context** | Reports to ops/finance leadership; owns the numbers |
| **Goals** | Hit SLA targets · control cost · grow capacity without overhiring · retain technicians · prove ROI |
| **Frustrations** | No real-time visibility · reactive reporting · can't explain variances · capacity planning by spreadsheet |
| **Tech comfort** | Medium; lives in analytics dashboards |
| **Capabilities needed** | View analytics · monitor productivity · track SLA compliance · analyze cost · forecast demand · plan capacity |
| **Success looks like** | "I can see utilization, FTFR, SLA, and cost in real time, explain every trend, and plan next week with confidence." |

### 1.5 Sanjay Rao — **The System Admin / IT** (supporting persona)
| | |
|---|---|
| **Role** | Configures, integrates, secures, and monitors the platform |
| **Goals** | Safe rollout · clean integrations (CRM/ERP/maps) · RBAC · auditability · control AI autonomy |
| **Capabilities needed** | Configure vertical packs · tune optimization weights · set autonomy policy · manage roles · view audit & model logs |

---

## 2. User Stories

Priority: **P0** (POC must-have), **P1** (should), **P2** (later).

### 2.1 Customer (Priya)

| ID | Story | Acceptance criteria | Maps to | Pri |
|----|-------|---------------------|---------|-----|
| US-C1 | As a customer, I want to describe my problem in my own words so that I don't have to fit it into rigid forms. | Free-text/voice intake; AI classifies + may ask 1–2 clarifying questions; I see it understood me. | FR-1, FR-5.1, FR-5.4 | P0 |
| US-C2 | As a customer, I want a precise ETA and live tracking so that I'm not stuck waiting all day. | After assignment I get an ETA + a live map link; ETA updates if the tech is delayed. | FR-10.2, FR-10.3 | P0 |
| US-C3 | As a customer, I want proactive updates if things change so that I'm never left guessing. | If the tech is delayed/reassigned, I'm auto-notified with the new ETA + reason. | FR-10.4 | P0 |
| US-C4 | As a customer, I want to reschedule easily so that I'm not forced into a bad window. | I can pick from offered windows; the system reschedules + confirms. | FR-10.5 | P1 |
| US-C5 | As a customer, I want to rate the service so that quality is tracked. | Post-job rating + comment; feeds sentiment + tech score. | FR-10.6 | P0 |
| US-C6 | As a customer, I want simple problems solved without a visit so that I'm not waiting unnecessarily. | Guided remote troubleshooting; resolves or converts to a WO. | FR-6.4, UC-12 | P1 |

### 2.2 Dispatcher (Marcus)

| ID | Story | Acceptance criteria | Maps to | Pri |
|----|-------|---------------------|---------|-----|
| US-D1 | As a dispatcher, I want a live map+list board so that I see the whole operation at a glance. | Real-time WO + tech states, color-coded by status/SLA risk; updates ≤2 s. | FR-8.1, NFR-P3 | P0 |
| US-D2 | As a dispatcher, I want the AI to recommend the best tech so that I don't assign by gut. | Each new WO shows a ranked recommendation + confidence; 1-click accept. | FR-4.1, FR-8.2 | P0 |
| US-D3 | As a dispatcher, I want to know *why* a tech was chosen so that I can trust or challenge it. | Explainability drawer with NL reason + objective breakdown + alternatives. | FR-4.7, FR-6.1, FR-8.5 | P0 |
| US-D4 | As a dispatcher, I want to override any assignment so that I keep control. | I can reassign with a reason in ≤3 clicks; system re-optimizes the rest + logs the override. | FR-4.8, NFR-U1 | P0 |
| US-D5 | As a dispatcher, I want SLA risks surfaced early so that I prevent breaches. | Ranked SLA-risk panel with recommended actions; updates live. | FR-4.5, FR-8.3 | P0 |
| US-D6 | As a dispatcher, I want disruptions handled automatically so that one event doesn't derail my day. | On delay/sick-leave/emergency, AI proposes an absorb/re-route plan to approve. | FR-4.4, FR-4.9 | P0 |
| US-D7 | As a dispatcher, I want to ask the system questions so that I get answers without digging. | Conversational console answers "what's at risk / who's overloaded / summarize". | FR-6.2 | P1 |
| US-D8 | As a dispatcher, I want to drag-reassign on a schedule view so that manual tweaks are easy. | Gantt drag triggers re-optimization + validation. | FR-8.4 | P1 |

### 2.3 Field Technician (Dave)

| ID | Story | Acceptance criteria | Maps to | Pri |
|----|-------|---------------------|---------|-----|
| US-T1 | As a technician, I want my optimized day on my phone so that I don't plan my own route. | Sequenced job list with windows, addresses, priority. | FR-9.1 | P0 |
| US-T2 | As a technician, I want each job's details + required parts before I arrive so that I show up prepared. | Job card shows issue, asset history, required skills/parts, van-stock check. | FR-9.6, FR-6.4 | P0 |
| US-T3 | As a technician, I want one-tap navigation so that I get there fast. | Deep-link to maps; shares live ETA with customer. | FR-9.3 | P0 |
| US-T4 | As a technician, I want to update job status easily so that everyone stays informed. | Accept/start/pause/complete in ≤2 taps; emits events. | FR-9.2, NFR-U2 | P0 |
| US-T5 | As a technician, I want photo upload, signature, and checklists so that I capture proof of work. | Attach photos, capture e-signature, complete dynamic checklist. | FR-9.4 | P0 |
| US-T6 | As a technician, I want the app to draft my service report so that I do less paperwork. | AI drafts report from notes/photos; I review + submit. | FR-9.5, FR-6.4 | P1 |
| US-T7 | As a technician, I want to request a part so that I can complete a job needing a missing part. | Parts request with urgency; system finds nearest source / books follow-up. | FR-9.6, UC-9 | P0 |
| US-T8 | As a technician, I want core functions to work offline so that no signal doesn't stop me. | View jobs + capture data offline; sync on reconnect. | FR-9.7 | P1 |

### 2.4 Service Manager (Elena)

| ID | Story | Acceptance criteria | Maps to | Pri |
|----|-------|---------------------|---------|-----|
| US-M1 | As a manager, I want a live KPI dashboard so that I know how the operation is performing. | Utilization, FTFR, SLA, travel, CSAT, cost — live + trends. | FR-8.6 | P0 |
| US-M2 | As a manager, I want before/after AI comparisons so that I can prove ROI. | Toggle baseline vs AI-optimized metrics. | FR-8.6, §12 | P0 |
| US-M3 | As a manager, I want demand forecasts so that I can plan capacity. | Volume forecast by region/skill/horizon; flags gaps. | FR-7.7 | P1 |
| US-M4 | As a manager, I want to explain variances so that I can answer leadership. | Ask the assistant "why did X change?"; grounded answer. | FR-6.2 | P1 |
| US-M5 | As a manager, I want fair workload distribution so that I retain technicians. | Workload-balance view + alerts on overload. | FR-3.7, UC-18 | P1 |

### 2.5 System Admin (Sanjay)

| ID | Story | Acceptance criteria | Maps to | Pri |
|----|-------|---------------------|---------|-----|
| US-A1 | As an admin, I want to configure my vertical so that the system fits my business. | Edit skills, SLA templates, parts, checklists, priority rules. | FR-12.1 | P0 |
| US-A2 | As an admin, I want to set AI autonomy so that I control what auto-commits. | Per WO type/priority: auto-commit vs approve vs manual. | FR-12.4 | P0 |
| US-A3 | As an admin, I want to tune optimization weights so that priorities match strategy. | Adjust travel/SLA/balance/cost weights; preview effect. | FR-12.2 | P1 |
| US-A4 | As an admin, I want RBAC so that people see only what they should. | Role-based access per persona; audited. | FR-12.3, NFR-Sec1 | P0 |
| US-A5 | As an admin, I want audit + model logs so that decisions are traceable. | View AI decisions, overrides, model versions, drift. | FR-12.5, NFR-X1/X2 | P1 |

---

## 3. Story map (release slices)

```mermaid
flowchart LR
    subgraph Backbone["User activities"]
      R["Report issue"] --> A["Assign tech"] --> E["Execute job"] --> C["Close + learn"]
    end
    R --- US-C1
    R --- US-C2
    A --- US-D2
    A --- US-D3
    A --- US-D4
    A --- US-D5
    E --- US-T1
    E --- US-T3
    E --- US-T4
    E --- US-T5
    C --- US-C5
    C --- US-M1
    C --- US-M2
```

**POC slice (P0):** US-C1,2,3,5 · US-D1–D6 · US-T1–T5,T7 · US-M1,M2 · US-A1,A2,A4 — this is the demoable end-to-end loop.

---

*Next: [09 · Workflows & Sequence Diagrams →](09-Workflows-and-Sequence-Diagrams.md)*
