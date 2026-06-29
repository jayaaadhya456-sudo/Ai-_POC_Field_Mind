# FieldMind AI — Concept Document

**Prepared by:** Motiveminds Consulting Pvt. Ltd.
**Solution:** FieldMind AI — an AI decision layer for field-service operations
**Audience:** CTO, Head of O&M / Facilities, and leadership review
**Tuned for:** Vena Group (renewable energy O&M) · Alghanim (facilities management)

---

## 1. Executive summary

Field-service operations live or die on three decisions, made hundreds of times a day, today by
people under time pressure: *what is this work order, who should do it, and what happens to the
schedule when something breaks the plan.* Those decisions consume your most experienced operators'
time, and when they go wrong they cost generation, SLA penalties, wasted travel, and repeat visits.

**FieldMind AI automates those three decisions** and sits on top of the systems you already run —
SCADA and asset-performance platforms in renewable O&M; CAFM, BMS and helpdesk in facilities. It
does not replace them, and it is **not another system of record**. It is the decision layer that
makes the calls those systems leave to a human, and logs why.

It does three things, plus two that make the first three trustworthy and visible:

1. **Understand** every incoming work order — alarm, ticket, or call — and turn it into a structured
   record: asset, fault, priority with drivers, required skills and parts, SLA, and business impact.
2. **Dispatch** the right technician — filtered hard on certification, zone, shift and parts, then
   ranked on travel/ETA, SLA risk, asset criticality, workload, first-time-fix and skill.
3. **Reschedule** dynamically when an emergency, decline, or delay disrupts the plan — re-optimising
   the affected slice and presenting ranked, approvable trade-offs.

Plus **alarm/ticket correlation** ("one outage, not fifty tickets") and **leadership dashboards with
a queryable audit trail of every AI decision.**

The defining design choice — and the one a CTO should hold us to — is this: **the language model
narrates; a deterministic optimiser decides.** Eligibility, SLA, ranking and rescheduling are
explainable algorithms operating on *your* data and rules, not a black box. Every decision is
logged with its inputs, scores, and the human who approved or overrode it.

One codebase serves both businesses through a **domain pack** mechanism that re-skins data, rules,
impact model and branding without forking the engine — proven today across a renewable pack, a
facilities pack, and a telecom baseline, switchable live.

---

## 2. The operational problem

As assets, buildings and service requests grow, manually triaging each request, choosing the right
technician, and re-juggling schedules under disruption becomes slow, error-prone and expensive. The
vocabulary differs between renewable O&M and facilities; the five pains are identical.

| Pain (manual today) | Consequence | FieldMind answer |
|---|---|---|
| Manual work-order prioritisation | delayed response, SLA risk, operator overload | **Agent 1 — Understanding** |
| Manual technician assignment | wrong tech, extra travel, low first-time-fix | **Agent 2 — Dispatch** |
| Manual schedule changes on disruption | SLA delays, firefighting | **Agent 3 — Reschedule** + auto-reassign |
| Alarm/ticket floods from one failure | duplicate trucks, alarm fatigue | **Correlation engine** |
| No live operational visibility | reactive management, no ROI proof | **Dashboards + audit trail** |

### 2.1 Renewable energy O&M (Vena Group)

Vena Energy develops, owns and **operates its own assets** — solar, onshore and offshore wind, BESS
and hybrid projects — distributed across the Asia-Pacific region (Japan, South Korea, Taiwan,
Australia, Southeast Asia and India), with roughly 3 GW operational of a much larger portfolio. Vena
deliberately runs an **in-house O&M model rather than outsourcing to third-party contractors**, and
tracks asset performance from a **regional monitoring facility in Bangalore plus local monitoring
facilities** at the plants.

That control room is where the problem lives. Work originates from **SCADA alarms** streaming from
inverters, transformers, BESS and meters — often from **different OEMs across different countries and
time zones.** A single equipment failure fires **many consequential alarms.** A monitoring engineer
reviews each alarm, checks history, and manually creates a work order; a dispatcher then finds an
engineer who frequently travels a long distance to a remote plant. Every minute of inverter,
transformer or BESS downtime is **lost generation — and, under pay-as-produced and PPA structures,
lost revenue and exposure on availability commitments.** The economic owner of this problem is not
abstract: it is generation yield and contracted availability, watched by institutional investors.

### 2.2 Facilities management (Alghanim)

Alghanim's facility-management business maintains some of Kuwait's most critical and high-profile
buildings — **Al Razi Hospital (the country's largest orthopedic hospital), the Sheikh Abdullah Al
Salem Cultural Centre, the Audi showroom, and commercial properties.** Scope spans HVAC, electrical,
plumbing, BMS, fire and life-safety, and lifts, on modern CAFM/EAM foundations. FieldMind adds an AI
decision layer on top of that stack.

Three facts about this market shape the value:

- **HVAC dominates.** In the region, **over 60% of energy use is air-conditioning**, and Kuwait's
  summer drives demand spikes that overload technicians and put SLAs at risk. Cooling is the centre
  of gravity for both prioritisation and dispatch.
- **Skilled technicians are scarce.** There is a structural shortage of trained HVAC, electrical and
  plumbing technicians; providers depend on expatriate labour under localisation pressure, and
  training a single HVAC technician takes months. **When certified labour is the binding constraint,
  optimising how each scarce engineer is deployed is the highest-value lever in the business.**
- **Contracts are moving to performance-based SLAs** with penalties, and clients increasingly demand
  energy and sustainability reporting. Visibility and provable compliance are becoming table stakes.

Impact here is **occupants and life-safety** — in Al Razi's case, operating theatres, radiology and
imaging, and post-surgical recovery wards, where a cooling failure is a clinical and equipment risk,
not a comfort issue.

---

## 3. The solution — three AI agents + correlation + dashboards

```
Intake ─▶ Agent 1: Understand ─▶ Agent 2: Dispatch ─▶ Schedule ─▶ Agent 3: Reschedule
 (SCADA / CAFM / call)          (assign best tech)               (on emergency/decline)
            │                                                          │
            └────────── Correlation: many alarms → one incident ──────┘
                                   │
                          Dashboards + Audit trail
```

Each agent automates a decision that a person makes manually today.

- **Agent 1 — Understanding** turns free-text or an alarm into a structured work order: issue type
  with a taxonomy code, priority with the drivers behind it, root-cause candidates, required skills
  and parts, estimated duration, business impact, and dispatch readiness. *The decision automated:
  "what is this, and how urgent."*
- **Agent 2 — Dispatch** applies a **hard feasibility filter** (certification, zone, shift, parts)
  that nothing can out-score, then a **weighted multi-objective score** across travel/ETA, SLA risk,
  asset criticality, workload balance, first-time-fix and skill proficiency — with selectable
  strategies (Balanced / SLA-first / Travel-first). *The decision automated: "who should go, and
  why."*
- **Agent 3 — Reschedule** responds to an emergency, decline or delay by re-optimising only the
  affected slice of the schedule and presenting ranked trade-off options to approve — or instantly
  auto-reassigning a declined job to the next-best engineer. *The decision automated: "what happens
  to the plan now."*
- **Correlation** groups co-located, co-timed alarms and tickets into a single parent incident with
  one owner — so one failure dispatches one crew, not five duplicate trucks.
- **Dashboards + audit** expose before/after KPIs and a queryable log of every decision — inputs,
  scores, choice, actor and timestamp.

---

## 4. The trust story — what a CTO needs to hear

This is the section to interrogate. FieldMind is designed so that the parts that must be reliable are
not entrusted to a probabilistic model.

**The LLM narrates; the optimiser decides.** Language understanding — reading an alarm or a ticket —
uses an LLM. Every *decision* with operational or contractual consequence (eligibility, SLA,
ranking, rescheduling) is made by deterministic, explainable algorithms. The model proposes
structure and explanation; it does not set priority or pick the engineer.

**Compliance-critical values come from your data, never the model.** SLA targets are looked up from
your **policy table** (for example, a hospital-tier 15-minute response, or a generation-asset
priority), and eligibility comes from hard rules on certification and parts. The model cannot invent
an SLA or qualify an uncertified technician.

**Human-in-the-loop by design.** Confidence thresholds route low-certainty work to a person.
Dispatchers approve or override recommendations. Nothing unsafe auto-executes, and the auto-reassign
path is bounded to the cases you authorise.

**Auditable by design.** Every agent decision is logged with its full context. This is the
human-oversight and accountability story regulators increasingly expect, and the evidence base your
own operations, compliance and — in a consolidating market — due-diligence teams can query.

**Augment, don't replace — a decision layer, not a system of record.** FieldMind integrates with
your existing SCADA, asset-performance, EAM, CAFM and BMS systems. It does not duplicate them and
does not become the place your data lives. It makes the dispatch and reschedule decisions those
systems leave to a human, and writes the reasoning back. This matters because your stack already
contains work-order and scheduling features; FieldMind's value is the **AI optimisation and
correlation that sits above them**, normalising across OEMs and platforms.

> *POC note (for the technical reviewer):* in the proof of concept the agent loop runs against its
> own seeded operational store so it can run offline and reproducibly. In production the same loop
> reads from, and writes results back to, your systems of record — it is the decision layer, not the
> master of your data.

---

## 5. Architecture & integration

FieldMind is a thin, integrable decision layer, not a platform migration.

**Where it sits.** Your monitoring and management systems remain the source of truth. FieldMind
ingests events from them, runs the agent loop, and returns structured work orders, ranked dispatch
recommendations and reschedule options — surfaced in a dispatcher console and a technician mobile
app, and written back to your systems of record.

**Integration surface.**
- *Renewable O&M:* SCADA / asset-performance event streams, plus email, phone and mobile intake.
- *Facilities:* CAFM, BMS and helpdesk feeds, plus phone and email.
- Outputs flow to the dispatcher console, the technician progressive web app, and back to the EAM/
  CMMS/CAFM of record.

**Engine components (production-grade today):** the multi-objective optimiser, the work-order state
machine, the SLA policy-lookup, the correlation engine, and the decision audit log. These are
deterministic and explainable.

**Deployment model.** The agent loop runs against your data offline and reproducibly in the POC, and
is designed to deploy into your environment for the pilot. Domain packs carry the data model, rules,
impact model and branding per business — so onboarding a new plant portfolio or building portfolio
is configuration, not re-engineering.

---

## 6. Security, data governance & compliance

Designed for a leadership team that will and should ask "where does our data go, and what does the
model see."

**Separation of model and decision data.** The LLM operates on the unstructured text of an alarm or
ticket to produce structure and narration. The values that govern outcomes — SLA targets,
certifications, asset criticality — are read from your controlled tables by deterministic code. The
model is not in the path of any compliance-critical value.

**Data residency and footprint.** FieldMind is a decision layer, not a data lake; it holds the
operational context needed to make and explain a decision, and writes results back to your systems.
Deployment is designed to respect your data-residency and tenancy requirements, and to keep
sensitive operational data within your environment.

**Auditability and oversight.** The decision log provides a complete, queryable record for internal
governance and external review — every input, score, choice, actor and timestamp.

**Regulatory alignment — adaptable to your jurisdiction.** The human-oversight and audit design is
built to the standard of emerging AI-governance regimes (the EU AI Act's human-oversight
expectations are used as a design reference), and is intended to map to the regimes that actually
govern each deployment:
- *India (renewable):* the Digital Personal Data Protection (DPDP) Act, and the CEA's emerging
  cyber-security framework for the power sector.
- *Kuwait (facilities):* applicable data-protection and health-data norms, and hospital and
  life-safety codes.

---

## 7. Per-industry fit

The engine — optimiser, agents, state machine, correlation, API and dashboards — is identical across
both businesses. The domain pack changes the world it operates in.

| Capability | Vena (renewable O&M) | Alghanim (facilities) |
|---|---|---|
| Intake channel | SCADA / asset-performance alarms, email, phone, mobile | Helpdesk, CAFM, BMS, phone, email |
| Asset / fault taxonomy | Inverter, transformer, BESS, solar string, wind turbine | HVAC, electrical, plumbing, BMS, fire/life-safety, lifts |
| Skills | INVERTER_CERT, HV_TRANSFORMER, BMS_CERT, GRID_TIE… | HVAC_CERTIFIED, CHILLER_TECH, ELECTRICAL, FIRE_ALARM… |
| Impact model | **kW / generation at risk, grid-export status, revenue risk** (contracted-availability and curtailment weighting are a pilot enhancement) | **Occupants affected, life-safety (theatres / imaging / recovery), building tier** |
| Sites / zones | Distributed APAC plants, monitored from a Bangalore ROC | Al Razi Hospital, Sheikh Abdullah Al Salem Cultural Centre, Audi showroom, commercial properties (Kuwait) |
| Strongest economic lever | Fleet-wide WO standardisation + faster repair on revenue-critical assets across remote, multi-OEM plants | **Utilisation and first-time-fix of scarce certified technicians**, plus SLA-penalty avoidance |
| Hero scenario | Inverter high-temp shutdown / BESS thermal event (P1) | Al Razi orthopedic cooling failure (P1) |

### 7.1 Hero scenario — renewable (Vena)

An inverter overheats — 65 °C climbing to shutdown. Today, the Bangalore ROC reviews the alarm and
creates a work order over 20–60 minutes; an engineer is assigned and may travel 85 km; five
consequential alarms become five duplicate tickets; downtime runs to ~5 hours. With FieldMind, the
SCADA alarm becomes a structured P1 work order in seconds (INVERTER_CERT + GRID_TIE, parts
pre-listed, generation-at-risk flagged); the nearest certified engineer (12 km) is auto-selected and
notified; the high-temp, fan-fault and power-zero alarms collapse into **one incident, one
engineer**; downtime falls below 2 hours. A BESS thermal event runs the same loop with storage-
specific skills and a higher asset-value weighting.

### 7.2 Hero scenario — facilities (Alghanim)

"AC not cooling in Ward 3" at Al Razi Hospital during a Kuwait summer afternoon. FieldMind classifies
it P1 in seconds (HVAC_CERTIFIED + CHILLER_TECH), applies the **hospital-tier 15-minute response SLA
from the policy table**, and frames impact precisely — heat-critical zones including theatres,
imaging and recovery. Only chiller-certified engineers qualify; the nearest inside SLA is ranked
first. A chiller trip that would otherwise spawn dozens of "no cooling" tickets across floors
collapses into **one incident, one crew**. A decline auto-reassigns; a fire or lift emergency
triggers a ranked re-plan.

---

## 8. Expected business outcomes

What changes, and the lever behind it:

- **Faster work-order processing** — instant, standardised understanding instead of minutes of
  manual triage, consistent across OEMs, buildings and shifts.
- **Reduced manual dispatch** — the right technician chosen and justified automatically.
- **Higher first-time-fix** — right skills and right parts on the first visit. *(In facilities, this
  is the headline: it directly offsets the scarce-certified-technician constraint.)*
- **Higher workforce utilisation** — distance- and capacity-aware assignment gets more right-first-
  time work out of each engineer. *(The strongest economic argument where skilled labour is scarce.)*
- **Better SLA compliance and penalty avoidance** — SLA-aware prioritisation and rescheduling.
- **Less generation loss / lower travel and callout cost** — faster repair on revenue-critical
  assets; fewer duplicate trucks via correlation.
- **Operational visibility, ROI proof, and compliance evidence** — live dashboards and an audit
  trail that doubles as contract-compliance and (in a consolidating renewable market) due-diligence
  evidence.

### Indicative POC results — to be proven on your data in the pilot

| KPI | Indicative (POC) | How measured |
|---|---|---|
| SLA compliance | 82% → 97% | from outcomes |
| First-time fix | 78% → 90% | from outcomes |
| Dispatch time | 15 min → ~28 s | illustrative |
| Workforce utilisation | 58% → 79% | illustrative |
| Travel index | 1.00 → 0.82 | illustrative |
| Manual effort | 1.00 → 0.25 | illustrative |

These figures come from a small POC dataset; some are outcome-measured and some illustrative. **We
do not present them as your numbers — the pilot measures them on your data.** Cost avoidance is
computed by a transparent, localised method rather than a single headline figure: for renewable,
*minutes of asset downtime avoided × tariff / availability value*; for facilities, *after-hours
callouts and repeat visits avoided × your rate, plus SLA penalties avoided* — expressed in your
currency (₹ for the renewable deployment, KWD for the Kuwait deployment).

---

## 9. Deployment path & maturity

We are candid about what is production-grade today and what is deliberately POC-grade and gets
re-platformed for production — CTOs should weight honesty about maturity heavily.

| Capability | Status |
|---|---|
| AI Work-Order Understanding (Agent 1) | ✅ Built |
| Intelligent Dispatch (Agent 2) | ✅ Built |
| Dynamic Rescheduling (Agent 3) + auto-reassign | ✅ Built |
| Alarm/Ticket Correlation | ✅ Built |
| Dispatcher console + Technician PWA | ✅ Built |
| Executive dashboard + audit trail | ✅ Built |
| Domain packs (renewable, facilities, telecom) + live switch | ✅ Built |
| Predictive maintenance | 🟡 Future phase |
| Seasonal / surge capacity planning | 🟡 Future phase |

**Honest production boundary.** Three components are intentionally POC-grade and re-platform cleanly
(the production code paths are already designed for them):

- **Understanding** — deterministic keyword rules today → **production LLM** (code path implemented).
- **Maps / ETA** — straight-line distance today → **drive-time routing** in production.
- **Event bus and vector store** — lightweight POC components today → durable managed services in
  production.

The decision engine, state machine, SLA policy lookup and audit trail are **production-grade today.**

**Phases.**
- *Phase 1 — POC (done):* the full agent loop, offline and reproducible.
- *Phase 2 — Pilot (6–8 weeks):* one plant (renewable) or one building portfolio (facilities) on a
  live feed, production understanding and routing on, before/after measured on your data, mobile
  rollout.
- *Phase 3 — Production:* multi-site, EAM/CMMS integration, durable bus and managed data, executive
  analytics, handover.
- *Beyond:* predictive maintenance; seasonal / summer-surge capacity planning.

---

## 10. The ask

Run a **6–8 week pilot** on one plant (Vena) or one building portfolio (Alghanim). We connect a live
feed, switch on production understanding and routing, and prove the KPIs on your own data — then put
the audit trail in front of your operations and compliance teams.

**FieldMind AI — the LLM explains, the optimiser decides, your team stays in control.**

*Motiveminds Consulting Pvt. Ltd.*

*Companion documents: Architecture Document · POC Package · Vena and Alghanim case studies.*
