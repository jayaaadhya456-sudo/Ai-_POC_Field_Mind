# 07 · Business Use Cases (25 real-world scenarios)

**Product:** FieldMind AI. Each use case follows the same shape so it's easy to demo and to map to requirements:

> **Trigger → What the AI does (step by step) → Outcome → Capabilities exercised**

Capability tags: `NLU` `Classify` `Predict` `Optimize` `Reoptimize` `Explain` `Notify` `Guardrail` `Forecast` `Sentiment`.

---

### UC-1 · Internet Outage Repair (Telecom/ISP)
**Trigger:** Customer (app): *"My internet has been down since this morning."*
**AI does:**
1. `NLU` parses → intent: outage; entity: home broadband.
2. `Classify` → `network_outage / fiber_no_signal`; confidence 0.91.
3. `Predict` → skill `fiber_repair ≥ L3`, part `ONT`, duration 75 min, priority P2, SLA due 14:00.
4. `Optimize` → searches skilled, available, nearby techs; checks van for ONT; pulls live ETAs; picks **John (3 km, has ONT, 95% FTFR)**.
5. `Explain` + `Notify` → customer gets ETA + live track link; John gets push.
**Outcome:** Assigned in <5 s, right tech + right part → first-time fix.
**Capabilities:** NLU, Classify, Predict, Optimize, Explain, Notify.

---

### UC-2 · Emergency Electrical Failure at a Hospital (Utilities)
**Trigger:** Hospital reports backup-power equipment failure (ICU at risk).
**AI does:**
1. `Classify` + `Predict` → **P1 critical**, requires `medical_gas`/`HV_electrical` certified tech.
2. `Guardrail` → only certified, allowed-zone techs considered (hard constraint).
3. `Reoptimize` → **pre-empts** lower-priority jobs; reroutes the nearest emergency-certified tech immediately.
4. `Notify` → affected lower-priority customers get auto-generated "running late" messages with new ETAs; manager is alerted.
**Outcome:** Critical job covered in minutes; collateral SLA impact minimized and communicated.
**Capabilities:** Classify, Predict, Guardrail, Reoptimize, Notify, Explain.

---

### UC-3 · Technician Running Late (Traffic Incident)
**Trigger:** GPS shows John stalled in traffic; ETA to next job slips 35 min.
**AI does:**
1. `Reoptimize` → impact detector flags the next job's SLA now at risk.
2. Evaluates: keep John (will breach) vs reassign to nearby Maria (free in 10 min).
3. Reassigns the at-risk job to Maria; resequences John's remaining route.
4. `Notify` → both customers updated proactively; dispatcher sees the change + reason.
**Outcome:** SLA saved without human intervention; customers informed before they complain.
**Capabilities:** Reoptimize, Optimize, Notify, Explain.

---

### UC-4 · Preventive / Scheduled Maintenance Wave (HVAC/Industrial)
**Trigger:** 240 quarterly PM visits due across the region next month.
**AI does:**
1. `Forecast` demand + capacity by skill/zone.
2. `Optimize` → batches PM visits into efficient geographic clusters, fills technician idle gaps around break-fix work, respects SLA windows.
3. Proposes a month-long plan; dispatcher approves in bulk.
**Outcome:** PM completed with minimal extra travel by using slack capacity; no overtime spike.
**Capabilities:** Forecast, Optimize, Explain.

---

### UC-5 · Warranty Service Visit (Appliance Repair)
**Trigger:** Customer reports a fault on an in-warranty refrigerator.
**AI does:**
1. `Customer-360` → confirms active manufacturer warranty; flags labor/parts covered.
2. `Predict` parts (likely compressor relay) and books a tech carrying that part.
3. Tags the WO as **warranty** so billing/ERP bills the manufacturer, not the customer.
**Outcome:** Correct financial routing + first-time fix; no customer charge dispute.
**Capabilities:** Classify, Predict, Optimize, Explain.

---

### UC-6 · Repeat Failure / Chronic Asset (Telecom)
**Trigger:** Third outage on the same line in 30 days.
**AI does:**
1. Detects **repeat-failure** pattern from service history.
2. Escalates priority + assigns a **senior** tech (not the cheapest), and adds an inspection checklist for root cause.
3. `Predict` (failure model) recommends proactive replacement of the suspect component.
4. Flags the customer as **churn-risk**; manager notified.
**Outcome:** Breaks the repeat-truck-roll cycle; protects an at-risk account.
**Capabilities:** Predict, Classify, Optimize, Sentiment, Explain.

---

### UC-7 · Multi-Day Installation Project (Solar)
**Trigger:** Residential solar install needs survey + install + inspection across 3 days.
**AI does:**
1. Splits into a **parent WO with child visits** (survey → install crew → inspection).
2. Schedules each visit with the right skill/crew, sequencing days to honor dependencies and weather windows.
3. If day-1 survey finds extra work, `Reoptimize` adjusts day-2/3 parts and crew.
**Outcome:** Coordinated multi-visit project managed automatically; faster revenue recognition.
**Capabilities:** Optimize, Predict, Reoptimize, Explain.

---

### UC-8 · Technician Sick Leave (Morning of)
**Trigger:** Tech Dave calls in sick at 7:00 with 6 jobs booked.
**AI does:**
1. `Reoptimize` → redistributes Dave's 6 jobs across available techs by skill/proximity/SLA.
2. Two low-priority jobs that can't be absorbed are auto-offered new windows to customers.
3. Dispatcher sees a single "absorb plan" to approve.
**Outcome:** A disruption that used to wreck a dispatcher's morning is resolved in seconds.
**Capabilities:** Reoptimize, Optimize, Notify, Explain.

---

### UC-9 · Missing / Wrong Parts (Appliance Repair)
**Trigger:** On arrival, tech finds the actual fault needs a part not in the van.
**AI does:**
1. `check_parts` → locates the part at the nearest depot or in a colleague's van.
2. `Optimize` → either schedules a depot detour if it still meets SLA, arranges a parts hand-off, or books a **second visit** with the part guaranteed.
3. `Notify` customer with the realistic plan.
**Outcome:** No silent failed visit; the "no-part repeat roll" (a top FTFR killer) is minimized.
**Capabilities:** Predict, Optimize, Reoptimize, Notify.

---

### UC-10 · Pure Emergency Request (Utilities — Gas Leak)
**Trigger:** Caller: *"I smell gas in my kitchen."*
**AI does:**
1. `NLU` + `Classify` → **P1 life-safety**; immediate.
2. `Guardrail` → dispatch the nearest gas-certified responder; bypass normal queue.
3. `Notify` → safety instructions auto-sent to customer; internal escalation triggered.
**Outcome:** Fastest possible safe response; compliance + safety protocol followed automatically.
**Capabilities:** NLU, Classify, Guardrail, Optimize, Notify.

---

### UC-11 · VIP / Platinum Customer (Telecom B2B)
**Trigger:** A platinum-tier enterprise account opens a service ticket.
**AI does:**
1. `Customer-360` → recognizes VIP tier; applies tighter SLA and continuity preference.
2. `Optimize` weights **customer continuity** (same tech who knows the site) and **top performer**.
3. Assigns the best-fit senior tech; manager gets a heads-up.
**Outcome:** White-glove experience for high-value accounts, automatically.
**Capabilities:** Classify, Optimize, Explain, Notify.

---

### UC-12 · Remote Troubleshooting Deflection (ISP)
**Trigger:** Customer reports slow Wi-Fi.
**AI does:**
1. `NLU` + asset history → suspects a router reboot/config issue, not a line fault.
2. GenAI assistant guides the customer through **remote steps** (reboot, channel change) via chat.
3. If resolved → **no truck roll** (deflected); if not → converts to a WO with the right diagnosis pre-attached.
**Outcome:** Avoids unnecessary dispatch; saves a truck roll; faster resolution for the customer.
**Capabilities:** NLU, Classify, Explain, Predict.

---

### UC-13 · Customer Rescheduling (Self-Service)
**Trigger:** Customer taps "reschedule" — they won't be home this afternoon.
**AI does:**
1. Offers AI-computed open windows that fit routes efficiently.
2. On selection, `Reoptimize` slots the job and **backfills** the freed slot with another nearby job.
**Outcome:** No wasted trip; the freed capacity is immediately reused.
**Capabilities:** Reoptimize, Optimize, Notify.

---

### UC-14 · Peak Demand Surge — Heatwave (HVAC)
**Trigger:** A heatwave triples AC-failure calls in a day.
**AI does:**
1. `Forecast` flags the surge; recommends extending shifts / activating contractors.
2. `Optimize` triages: prioritize vulnerable customers (elderly, medical), cluster jobs tightly to maximize throughput.
3. Sets realistic expectations via `Notify` (honest ETAs, no false promises).
**Outcome:** Maximum jobs done under stress; fair prioritization; managed customer expectations.
**Capabilities:** Forecast, Classify, Optimize, Notify.

---

### UC-15 · Storm Outage — Mass Event (Utilities/Telecom)
**Trigger:** Storm knocks out service to thousands across multiple zones.
**AI does:**
1. Ingests outage cluster (and IoT/network alarms) → groups into **incident areas**.
2. `Optimize` for **maximum customers restored per technician-hour** (not FIFO); protects critical infrastructure first.
3. Provides a live restoration map + ETAs to customers and to the ops bridge.
**Outcome:** Coordinated mass-restoration that a human team can't compute in real time.
**Capabilities:** Forecast, Optimize, Reoptimize, Notify, Explain.

---

### UC-16 · SLA Breach Prevention (B2B Contract)
**Trigger:** Mid-afternoon, several gold-contract jobs are quietly trending late.
**AI does:**
1. `Predict` SLA-breach probability per open job; ranks risk.
2. Proactively reshuffles routes / reassigns to defuse the highest-risk breaches.
3. Surfaces residual risks to the dispatcher with recommended actions.
**Outcome:** Breaches prevented *before* they happen, not explained after.
**Capabilities:** Predict, Reoptimize, Explain.

---

### UC-17 · Skill-Mismatch Prevention (Industrial OEM)
**Trigger:** A complex CNC controller fault comes in; dispatcher about to assign a generalist.
**AI does:**
1. `Predict` required skill → specialist controller cert needed.
2. `Guardrail` blocks the generalist; recommends the certified specialist (even if farther).
3. `Explain` the trade-off: a longer drive now beats a failed visit + second trip.
**Outcome:** First-time fix on a high-stakes asset; avoids costly plant downtime.
**Capabilities:** Predict, Guardrail, Optimize, Explain.

---

### UC-18 · Workload Balancing / Burnout Prevention
**Trigger:** Star tech Maria is being hand-picked for everything; she's at 130% load while others idle.
**AI does:**
1. `Optimize` with a **workload-balance** objective spreads jobs more evenly.
2. Surfaces the imbalance to the manager with data.
**Outcome:** Reduced burnout/overtime; fairer distribution; better retention.
**Capabilities:** Optimize, Explain.

---

### UC-19 · IoT-Triggered Predictive Maintenance (Industrial/HVAC)
**Trigger:** A connected chiller's telemetry shows vibration trending toward failure.
**AI does:**
1. `Predict` (failure model) → likely bearing failure within ~10 days.
2. Auto-creates a **proactive WO**, predicts parts, schedules during low-disruption window.
3. `Explain` to the customer why a proactive visit now prevents a costly breakdown later.
**Outcome:** Failure prevented; unplanned downtime avoided; service contract value demonstrated.
**Capabilities:** Predict, Forecast, Optimize, Explain, Notify.

---

### UC-20 · Healthcare Home Visit — Time-Critical (Home Health)
**Trigger:** Oxygen-equipment delivery + setup for a discharged patient must happen before 18:00.
**AI does:**
1. `Classify` → time-critical, requires certified respiratory tech; HIPAA-sensitive data handled privately.
2. `Optimize` with a **hard deadline** and continuity (same nurse if possible).
3. `Guardrail` ensures only credentialed staff; PHI kept within compliant boundaries.
**Outcome:** Patient safety upheld; compliance maintained; on-time delivery.
**Capabilities:** Classify, Guardrail, Optimize, Notify.

---

### UC-21 · Last-Mile White-Glove Delivery + Install (Logistics)
**Trigger:** Large-appliance delivery with in-home install and old-unit haul-away.
**AI does:**
1. `Predict` duration (delivery + install + haul-away) and a 2-person crew need.
2. `Optimize` route + time window; coordinates crew + vehicle capacity.
3. Live `Notify` ETA to the customer (Uber-style).
**Outcome:** Accurate windows, fewer failed deliveries, higher ratings.
**Capabilities:** Predict, Optimize, Notify.

---

### UC-22 · "Why this technician?" Explainability Challenge (Dispatcher Trust)
**Trigger:** Dispatcher Marcus distrusts an AI assignment and asks: *"Why John and not Maria?"*
**AI does:**
1. `Explain` (RAG-grounded) → "John: 3 km, has the part, 95% FTFR on this fault. Maria: 12 min further and at 90% daily load; assigning her risks her 16:00 SLA job."
2. Shows the objective breakdown and ranked alternatives.
**Outcome:** Trust built through transparency; dispatcher accepts (or overrides with reason → learning signal).
**Capabilities:** Explain, Optimize.

---

### UC-23 · Dispatcher Override + Learning (Human-in-the-Loop)
**Trigger:** Marcus overrides: assigns Sam because the customer requested him from a prior visit.
**AI does:**
1. Accepts override; records reason ("customer continuity request").
2. `Reoptimize` the rest of the affected routes around the override.
3. Logs it as a **learning signal** — future runs weight continuity higher for this customer.
**Outcome:** Human judgment respected; the system gets smarter from it.
**Capabilities:** Reoptimize, Explain (learning loop).

---

### UC-24 · Negative-Sentiment Recovery (CX Save)
**Trigger:** A post-visit rating is 2★ with an angry comment.
**AI does:**
1. `Sentiment` flags it; `Predict` raises churn-risk.
2. Auto-creates a **follow-up/recovery task**, routes to a service manager, and proposes a goodwill action.
3. Prioritizes the customer's next interaction.
**Outcome:** At-risk customer caught early and recovered.
**Capabilities:** Sentiment, Predict, Notify.

---

### UC-25 · End-of-Day Auto Wrap & Next-Day Plan (Manager)
**Trigger:** Shift ends; manager Elena wants tomorrow's plan.
**AI does:**
1. GenAI assistant summarizes the day (jobs done, FTFR, SLA, travel, exceptions).
2. `Forecast` tomorrow's demand; `Optimize` a draft next-day schedule; flags capacity gaps.
3. Recommends overtime/contractor needs.
**Outcome:** Manager starts each day with a data-driven plan instead of a blank board.
**Capabilities:** Forecast, Optimize, Explain.

---

## Coverage matrix (against the brief's required scenarios)

| Required scenario | Covered by |
|-------------------|-----------|
| Internet outage repair | UC-1 |
| Emergency electrical (hospital) | UC-2 |
| Technician running late | UC-3 |
| Preventive maintenance | UC-4 |
| Warranty service | UC-5 |
| Repeat failures | UC-6 |
| Multi-day jobs | UC-7 |
| Technician sick leave | UC-8 |
| Missing parts | UC-9 |
| Emergency requests | UC-10 |
| VIP customers | UC-11 |
| Remote troubleshooting | UC-12 |
| Customer rescheduling | UC-13 |
| Peak demand management | UC-14, UC-15 |
| (Bonus) SLA prevention, skill match, workload, IoT predictive, healthcare, logistics, explainability, override/learning, sentiment recovery, EOD planning | UC-16 → UC-25 |

---

*Next: [08 · Personas & User Stories →](08-Personas-and-User-Stories.md)*
