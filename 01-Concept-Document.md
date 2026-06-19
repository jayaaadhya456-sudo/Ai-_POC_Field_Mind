# 01 · Concept Document

**Product:** FieldMind AI — AI-Powered Field Service Optimization & Intelligent Dispatch Platform
**Document purpose:** Establish the business problem, the vision, the market opportunity, and the value thesis that the rest of the POC is built on.

---

## 1. Executive Summary

Every field service organization runs on a deceptively simple question, asked hundreds of times a day:

> *"Which technician should go to which job, next, and in what order?"*

Today that question is answered by **human dispatchers** using experience, spreadsheets, whiteboards, and basic scheduling tools. It is one of the highest-leverage decisions in the business — it determines whether SLAs are met, whether the customer is happy, how much fuel and overtime is burned, and whether the job is fixed on the first visit. And it is almost always made **sub-optimally**, because no human can hold dozens of changing variables in their head across hundreds of jobs in real time.

**FieldMind AI** turns dispatch from a manual, reactive, gut-feel activity into an **autonomous, optimized, explainable** one. An AI Dispatcher Agent reads each incoming request, understands it, predicts what it needs, finds the mathematically best technician under real-world constraints, assigns automatically, explains its reasoning in plain English, and continuously re-optimizes as the day unfolds. Humans supervise and handle exceptions.

The result is a step-change in the metrics that matter: first-time fix rate, technician utilization, travel reduction, SLA compliance, and customer satisfaction — with a hard ROI story attached.

---

## 2. The Business Problem

### 2.1 Who has this problem

Any organization that sends people to physical locations to install, inspect, repair, or maintain things:

| Industry | What they dispatch for | What "bad dispatch" costs them |
|----------|------------------------|-------------------------------|
| **Telecommunications** | Fiber/cable installs, outage repair, CPE swaps | Mass-outage SLA penalties, churn, truck rolls |
| **Utilities (power/water/gas)** | Meter work, outage restoration, emergency leaks | Regulatory penalties, public safety, brand damage |
| **Solar installers** | Site surveys, panel/inverter installs, warranty fixes | Delayed revenue recognition, rework, NPS |
| **HVAC maintenance** | Seasonal PM, breakdown repair, installs | Peak-season overload, missed comfort SLAs |
| **Appliance repair** | In-home diagnosis + repair | Repeat visits (no part), wasted truck rolls |
| **Healthcare home services** | Nursing visits, equipment delivery, oxygen | Patient safety, compliance, time-critical care |
| **Internet Service Providers** | Activations, no-signal calls, line faults | Install backlog, NPS, competitive churn |
| **Logistics / last-mile** | Deliveries, returns, white-glove installs | Failed deliveries, redelivery cost, ratings |
| **Industrial equipment OEMs** | Preventive maintenance, breakdown, warranty | Plant downtime penalties, contract SLAs |

### 2.2 The core pain: manual dispatch

A typical dispatcher's day looks like this: a queue of new work orders, a board of technicians, a phone that won't stop ringing, and a set of SLA clocks ticking. They assign jobs by **memory and habit** — "give it to Mike, he's good and he's usually in that area." This breaks down constantly:

| Problem | What actually happens | Downstream impact |
|---------|----------------------|-------------------|
| **Wrong technician assigned** | A generalist sent to a specialist job | Can't fix it → second truck roll → SLA miss |
| **Skill mismatch** | Tech lacks the certification/skill for the asset | Job aborted, customer waits days |
| **Long travel distances** | Assignments ignore geography | 40%+ of paid time is driving, not fixing |
| **Traffic & delays** | Static schedules don't react to live traffic | Cascading lateness across the route |
| **Missed SLAs** | Priority not weighed against deadline | Contractual penalties, escalations |
| **Poor parts planning** | Tech arrives without the needed part | "No-part" repeat visits (a top FTFR killer) |
| **Unbalanced workload** | Stars overloaded, others idle | Burnout, attrition, overtime cost |
| **No optimization at scale** | Each job assigned in isolation | Globally poor routes & sequencing |
| **Reactive, not proactive** | Problems found when the customer calls | Firefighting instead of prevention |
| **Tribal knowledge** | Only veteran dispatchers "know the tricks" | Fragile ops, hard to scale or cover leave |

### 2.3 Why it's getting worse

- **Technician shortage.** Skilled field labor is scarce and aging out; every hour of a technician's time is more valuable and harder to replace.
- **Rising customer expectations.** Customers expect Uber-grade experiences: real-time ETA, live tracking, proactive updates. Field service still often offers "sometime between 8 and 5."
- **SLA-driven contracts.** B2B service contracts increasingly carry financial penalties for breaches.
- **Complexity explosion.** More asset types, more skills, more parts, more regulatory constraints.
- **Margin pressure.** Fuel, labor, and overtime costs are up; dispatch inefficiency goes straight to the bottom line.

### 2.4 Quantifying the pain (industry benchmarks)

- Field technicians spend only **~50–60% of paid time on actual work** ("wrench time"); the rest is travel, admin, and waiting.
- **First-time fix rates hover around 65–75%** in many service orgs — meaning 1 in 3–4 jobs needs a repeat visit.
- A repeat truck roll typically costs **$150–$600+** all-in (labor, vehicle, fuel, opportunity cost).
- **Missing/wrong parts is one of the top 3 causes** of failed first visits.
- Dispatchers commonly manage **15–25 technicians each**, and span-of-control collapses during peak demand or emergencies.

> These create the headline ROI opportunity: even modest gains in FTFR, utilization, and travel compound into large savings across a fleet.

---

## 3. The Vision

> **"Every service request is understood, optimally assigned, transparently explained, and continuously re-optimized — automatically — so humans focus only on the exceptions."**

FieldMind AI is an **AI co-worker for the dispatch desk**. It does not just schedule; it *reasons*. It behaves like your best, most tireless dispatcher — one who has memorized every technician's skills, watches live traffic on every road, knows the parts in every van, never forgets an SLA clock, and can justify every decision when asked.

### Design principles

1. **Autonomy with a human in the loop.** The AI decides by default; humans can always override, and every override is a learning signal.
2. **Explainability is non-negotiable.** No black-box assignments. Every decision comes with a plain-language "why."
3. **Optimize globally, not greedily.** The best assignment for *this* job considers its effect on *every other* job.
4. **Continuous, not one-shot.** The schedule is a living plan that re-optimizes as reality changes.
5. **Vertical-configurable, not bespoke.** One engine; industry packs for skills, SLAs, parts, and compliance.
6. **Trust through transparency.** Show the constraints, the trade-offs, and the confidence — let humans build trust over time.

---

## 4. The Solution in One Picture

```
                          ┌─────────────────────────────────────────┐
   Customer says:         │            FIELDMIND AI                  │
  "My internet has        │                                         │
   been down since   ───► │  1. UNDERSTAND  (NLP intent + classify) │
   this morning"          │  2. PREDICT     (skill, parts, duration,│
                          │                  SLA-risk via ML)        │
                          │  3. OPTIMIZE    (best tech via OR-Tools) │ ──► Technician
                          │  4. EXPLAIN     (RAG + LLM: "Why John?") │      assigned in
                          │  5. ADAPT       (re-route on traffic /   │      < 5 seconds,
                          │                  delay / emergency)       │      customer
                          └─────────────────────────────────────────┘      notified
```

The five capabilities map directly to the five sub-systems detailed in [04-AI-Architecture.md](04-AI-Architecture.md).

---

## 5. Why AI, and Why Now

| Enabler | Why it matters for FieldMind |
|---------|------------------------------|
| **Mature LLMs** (Claude, GPT) | Robust natural-language understanding of messy customer complaints; explainable reasoning; agentic tool-use |
| **RAG + vector search** | Ground the AI in *your* technician profiles, SLAs, manuals, and history — not generic knowledge |
| **Proven optimization (OR-Tools)** | Vehicle-routing & assignment problems are well-solved math; we apply them in real time |
| **Cheap real-time signals** | Maps/traffic/weather APIs and IoT telemetry are now commodity inputs |
| **Cloud + microservices** | Elastic scale for peak-demand surges (storms, outages) |

Three years ago, the "understand the complaint" and "explain the decision" parts were not reliably solvable. Today they are. That's the unlock that makes an *autonomous, explainable* dispatcher real — not just an auto-scheduler.

---

## 6. Market Opportunity

- The global **Field Service Management software market** is large and growing double-digits, driven by digitization of service operations and the labor shortage.
- The bigger prize is the **operational spend** FieldMind optimizes: field labor, fleet/fuel, overtime, SLA penalties, and truck rolls — typically the **largest controllable cost line** in a service business.
- **AI-native dispatch is an emerging category.** Incumbent FSM suites (large CRM-attached platforms and standalone FSM tools) offer scheduling and basic optimization, but few offer an *autonomous, explainable, LLM-driven dispatcher*. The differentiator is the combination of **agentic AI + optimization + explainability + continuous re-optimization** in one loop.

### Positioning statement

> *For field service operations leaders who are losing money and customers to inefficient manual dispatch, **FieldMind AI** is an AI-native dispatch platform that autonomously assigns the optimal technician to every job and explains every decision — unlike legacy FSM scheduling tools that still rely on human dispatchers and opaque rules.*

---

## 7. Value Thesis (the ROI story in brief)

For a representative mid-size operation of **200 technicians**:

- **Utilization** +15 pts → effectively ~30 "extra" technicians of capacity unlocked **without hiring**.
- **Travel** −33% → large fuel, vehicle, and time savings; more jobs per day.
- **First-time fix** +17 pts → far fewer repeat truck rolls (each $150–$600+).
- **SLA compliance** +14 pts → avoided penalties and reduced churn.
- **Dispatcher productivity** 2.5× span of control → flat headcount as volume grows.

The full, assumption-driven ROI model is in [12-Metrics-and-KPIs.md](12-Metrics-and-KPIs.md), and summarized for sales in [13-GTM-Presentation.md](13-GTM-Presentation.md).

---

## 8. Scope of the POC

**In scope (what we will demonstrably build):**
- AI Dispatcher Agent (understand → predict → optimize → explain → adapt)
- Web dashboard (dispatcher + service manager views)
- Technician mobile experience (job list, navigation, status, photos, parts)
- Customer request + live ETA tracking experience
- Core ML models (duration, SLA-breach, skill prediction) — POC-grade
- OR-Tools optimization engine
- Generative AI explainability assistant (RAG over technician/SLA/history data)
- Seeded, realistic demo dataset for 3 verticals (telecom, HVAC, utilities)

**Out of scope for POC (roadmap):** full offline-first mobile, production IoT ingestion at scale, billing/ERP write-back, digital twin, AR remote assist (see [14-Future-Roadmap.md](14-Future-Roadmap.md)).

---

## 9. Success Criteria for the POC

The POC is considered successful if, in a live demo on seeded data, it can:

1. Take a free-text complaint and correctly **classify** it + predict skill, parts, and duration.
2. **Auto-assign** the optimal technician in seconds, across ≥6 simultaneous constraints.
3. **Explain** the assignment in plain language, grounded in real profile/SLA/history data.
4. **React** live to an injected disruption (traffic/emergency/sick leave) and re-optimize.
5. Show a **before/after analytics dashboard** quantifying the improvement.
6. Let a human dispatcher **override** and have the system record and adapt.

---

*Next: [02 · Product Requirements Document →](02-PRD.md)*

