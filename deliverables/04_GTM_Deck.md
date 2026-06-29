---
marp: true
theme: default
paginate: true
title: FieldMind AI — Go-to-Market
---

<!--
Export to PowerPoint:
  npx @marp-team/marp-cli@latest deliverables/04_GTM_Deck.md -o FieldMind_GTM.pptx
Each "---" starts a new slide. The HTML comments are speaker notes, not shown on the slide.
-->

# FieldMind AI

### The decision layer for field-service operations

Understand the work. Dispatch the right engineer. Re-plan when reality breaks the plan.

Motiveminds Consulting Pvt. Ltd. — Proof of Concept

<!--
Open in one breath: "Every field-service operation runs on three decisions made hundreds of times a
day under time pressure. FieldMind automates those three decisions on top of the systems you already
run. It doesn't replace SCADA or CAFM — it makes the calls they leave to a human, and logs why."
-->

---

## The three decisions that run your operation

Made by hand today, hundreds of times a day, by your most experienced people:

1. **What is this work order?** — read the alarm or ticket, set priority, skill, SLA
2. **Who should do it?** — by certification, location, workload, first-time-fix
3. **What happens to the plan now?** — re-juggle when an emergency or a no-show hits

When these go wrong, the cost is concrete: lost generation, SLA penalties, wasted travel,
repeat visits, and burnt-out dispatchers.

---

## What FieldMind does

Three agents that make those decisions, and two capabilities that make them trustworthy and visible.

| | |
|---|---|
| **Agent 1 — Understand** | alarm / ticket / call → asset, fault, priority, skills, parts, SLA, impact |
| **Agent 2 — Dispatch** | eliminate the unqualified, rank the rest, recommend with a reason |
| **Agent 3 — Reschedule** | re-plan the affected slice on emergency, decline or delay |
| **Correlation** | one failure's many alarms → one incident, one crew |
| **Dashboards + audit** | before/after KPIs and a queryable log of every decision |

---

## The one design choice to hold us to

> **The language model narrates. A deterministic optimiser decides.**

- Reading the alarm is a language task — that uses an LLM.
- Eligibility, SLA, ranking and rescheduling are **explainable algorithms on your data and rules.**
- SLA targets come from **your policy table**, not the model. Certifications are **hard gates** —
  nothing out-scores a missing qualification.
- Every decision is **logged with its inputs, scores, and the human who approved it.**

This is the difference between an AI demo and an AI you can put in front of compliance.

---

## One product, two industries — proven, not promised

A **domain pack** re-skins the data, rules, impact model and branding. The engine never forks.

- **Renewable O&M (Vena):** SCADA alarms · inverters, transformers, BESS · *generation at risk*
- **Facilities (Alghanim):** helpdesk / CAFM / BMS · HVAC, electrical, fire, lifts · *occupants & life-safety*
- **Telecom:** the baseline the engine was first proven on

Switchable live from one screen. Onboarding a new portfolio is configuration, not re-engineering.

---

## Vena Energy — the operating reality

Vena develops, owns and **operates its own assets** — ~3 GW across Asia-Pacific, monitored from a
**regional control room in Bangalore** plus local facilities.

The problem lives in that control room:

- SCADA alarms stream from **inverters, transformers and BESS — many OEMs, many countries**
- one failure fires **many consequential alarms**; an engineer triages and writes the work order
- the assigned engineer often **travels far** to a remote plant
- every minute of downtime is **lost generation — and exposure on contracted availability**

<!-- Confirm the 3 GW / Bangalore / in-house-O&M facts against a current source before presenting. -->

---

## Vena — before and after

**An inverter overheats: 65 °C climbing to shutdown.**

| Today | With FieldMind |
|---|---|
| Control room reviews alarm, writes WO (20–60 min) | SCADA alarm → structured **P1** WO in seconds |
| Engineer assigned, travels **85 km** | **Nearest certified engineer (12 km)** auto-selected |
| 5 alarms → 5 duplicate tickets | High-temp + fan + power-zero → **one incident, one engineer** |
| Generation lost while it's sorted out | Generation-at-risk flagged; SLA-aware dispatch |
| **Downtime ≈ 5 hours** | **Downtime under 2 hours** |

A BESS thermal event runs the same loop with storage skills and a higher asset-value weighting.

---

## Alghanim — the operating reality

Alghanim maintains Kuwait's most critical buildings — **Al Razi Hospital** (the country's largest
orthopedic hospital), the **Sheikh Abdullah Al Salem Cultural Centre**, the Audi showroom, and
commercial properties.

Three facts set the value:

- **Cooling dominates** — over 60% of regional energy is air-conditioning; summer drives the surge
- **Certified labour is scarce** — a structural shortage; training an HVAC technician takes months
- **Contracts are going performance-based** — SLAs with penalties; compliance reporting expected

When skilled labour is the binding constraint, **how you deploy each scarce engineer is the business.**

<!-- Confirm "largest orthopedic hospital", the 60% AC figure, and the labour-scarcity points. -->

---

## Alghanim — before and after

**"AC not cooling in Ward 3," Al Razi Hospital, a summer afternoon.**

| Today | With FieldMind |
|---|---|
| Helpdesk logs it; dispatcher triages | **P1 in seconds**, with the drivers behind it |
| Is a ward critical? unclear | Impact: **theatres / imaging / recovery — life-safety, not comfort** |
| Generic SLA | **Hospital-tier 15-minute response, from the policy table** |
| Risk of an uncertified tech | Only **chiller-certified** engineers qualify; nearest inside SLA ranked first |
| Chiller trip → dozens of "no cooling" tickets | **One incident, one crew** |

A decline auto-reassigns; a fire or lift emergency triggers a ranked re-plan.

---

## Why it wins

- **Decisions in seconds, with a reason for every one** — not a black box
- **Hard-constraint safety** — never sends an unqualified engineer to a high-voltage or clinical fault
- **A self-healing schedule** — declines auto-reassign; emergencies get ranked, approvable re-plans
- **Alarm-storm correlation** — kills duplicate dispatch and alarm fatigue
- **One product per portfolio** — deploy fast, no per-client fork
- **ROI you can audit** — before/after KPIs plus a full decision log that doubles as compliance evidence

---

## Indicative outcomes — proven on your data in the pilot

| KPI | Indicative (POC) |
|---|---|
| SLA compliance | 82% → 97% |
| First-time fix | 78% → 90% |
| Dispatch time | 15 min → 28 s |
| Workforce utilisation | 58% → 79% |
| Travel index | 1.00 → 0.82 |
| Manual effort | 1.00 → 0.25 |

These come from a small POC dataset — SLA and first-time-fix are outcome-measured, the rest
illustrative. **We don't present them as your numbers; the pilot measures them on your operations.**
Cost avoidance is computed transparently and in your currency (₹ for Vena, KWD for Alghanim).

<!-- Don't oversell. The honesty about measured-vs-illustrative is a credibility asset with a CTO. -->

---

## What's built today

Built and verified: AI understanding, intelligent dispatch, dynamic rescheduling with auto-reassign,
alarm correlation, the dispatcher console, the technician mobile app, the executive dashboard with
audit trail, and the renewable + facilities + telecom domain packs with a live switch.

Future phases: predictive maintenance, and seasonal / summer-surge capacity planning.

*Verified: 57 unit + 5 integration tests passing, migration-drift clean, strict frontend build.*

---

## Honest maturity boundary

Three components are deliberately POC-grade, with the production path already designed:

- **Understanding** — keyword rules today → the production LLM (path implemented)
- **Maps / ETA** — straight-line distance today → drive-time routing in production
- **Event bus / vector store** — lightweight today → managed services in production

The decision engine, state machine, SLA lookup and audit trail are **production-grade today.**

In the POC, FieldMind holds its own seeded store so it runs offline. In production it is the decision
layer — it reads from and writes back to your systems of record.

---

## The path

- **Phase 1 — Proof of concept (done):** the full agent loop, offline and reproducible
- **Phase 2 — Pilot (6–8 weeks):** one plant or one building portfolio on a live feed; production
  understanding and routing on; before/after measured on your data; mobile rollout
- **Phase 3 — Production:** multi-site, EAM/CMMS integration, durable bus and managed data,
  executive analytics, handover
- **Beyond:** predictive maintenance; seasonal capacity planning

---

## The ask

Run a **six-to-eight-week pilot** — one plant for Vena, one building portfolio for Alghanim.

We connect a live feed, switch on the production understanding and routing, prove the KPIs on your
own data, and put the audit trail in front of your operations and compliance teams.

> **FieldMind AI — the model explains, the optimiser decides, your team stays in control.**

Motiveminds Consulting Pvt. Ltd.
