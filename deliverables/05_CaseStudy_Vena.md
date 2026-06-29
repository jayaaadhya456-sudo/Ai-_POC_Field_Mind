# Case Study — Vena Energy (Renewable Energy O&M)

**FieldMind AI · Renewable Ops** — turning a SCADA alarm into a fast, optimised, audited field
response.

*Prepared by Motiveminds Consulting Pvt. Ltd. Company specifics below should be confirmed against a
current source before external use.*

---

## The operator

Vena Energy develops, owns and operates its own renewable assets — solar, onshore and offshore
wind, BESS and hybrid projects — across the Asia-Pacific region, with roughly 3 GW operational of a
larger portfolio. Two facts about how Vena runs matter for where FieldMind fits. First, it runs an
**in-house O&M model** rather than handing maintenance to third-party contractors, so improvements to
the dispatch decision land directly on Vena's own cost and yield, not a vendor's. Second, it monitors
the fleet from a **regional control room in Bangalore** alongside local facilities at the plants —
which is exactly where work orders are born today.

## Where the problem lives

In that control room, work originates from **SCADA alarms** streaming off inverters, transformers,
BESS and meters — frequently from **different OEMs, in different countries and time zones**. The
sequence today is manual: an engineer reviews an alarm, checks history, and writes a work order over
twenty to sixty minutes; a dispatcher then finds an engineer who often travels a long way to a remote
site. A single equipment failure does not produce a single signal — it produces a **cascade of
consequential alarms**, which become duplicate tickets and confusion.

The economics are unforgiving. Every minute an inverter, transformer or BESS unit is down is **lost
generation**, and under pay-as-produced and PPA structures that is lost revenue and exposure against
contracted availability — the numbers institutional investors watch. So the cost of a slow or wrong
dispatch is not soft; it is yield.

## What FieldMind changes

FieldMind runs as the **renewable domain pack**: plants as zones, SCADA as the intake channel, and an
asset taxonomy of inverter, transformer, BESS, solar string and wind faults.

When an alarm such as *"Inverter INV-102 high temperature shutdown at 102 °C, fan fault"* arrives,
**Agent 1** turns it into a structured P1 work order in seconds — *Inverter — High-Temperature
Shutdown*, requiring inverter certification and grid-tie skills, with the cooling fan and temperature
sensor pre-listed as parts, the SLA drawn from the policy table, and the **generation at risk**
quantified. **Agent 2** eliminates every engineer who lacks the certification, is out of zone, off
shift or missing the part, then ranks the rest on travel, SLA risk, asset criticality, workload,
first-time-fix and skill — recommending the nearest qualified engineer with a reason a dispatcher can
read. **Agent 3** handles the disruption that always follows: a transformer-trip emergency re-plans
the affected plant into ranked trade-offs to approve, and a technician decline auto-reassigns the job
to the next-best engineer with no dispatcher action. And **correlation** does what the control room
cannot do fast enough by hand — it fuses the high-temperature, fan-failure and power-zero alarms into
**one incident with one owner**, instead of three trucks chasing the same fault.

## The flagship scenario, before and after

An afternoon inverter overheat — 65 °C climbing through 78, 92, to 105 °C and shutdown.

| Step | Today | With FieldMind |
|---|---|---|
| Detect | inverter trips; generation lost | sensor → SCADA alarm |
| Create the work order | control room reviews, writes WO (20–60 min) | AI auto-creates a structured P1 in seconds — skills and parts attached |
| Assign | engineer assigned, travels **85 km** | GPS + workload checked; **nearest certified engineer, 12 km**, notified on mobile |
| Duplicates | 5 alarms → 5 tickets | **one incident, one engineer** |
| **Downtime** | **≈ 5 hours** | **under 2 hours** |

The same loop covers a BESS thermal event, with storage-specific skills and a higher asset-value
weighting on the score.

## Why it matters to Vena

The strongest argument here is fleet-wide consistency on revenue-critical assets. A multi-OEM,
multi-country fleet monitored from one control room benefits enormously from **standardised, instant
work-order understanding** and **distance- and certification-aware dispatch** — the difference between
a five-hour and a sub-two-hour restoration repeated across hundreds of events a month. The audit
trail is a second, quieter benefit: in a consolidating renewable market it is the kind of operational
evidence that supports both contract-availability reporting and investor due diligence.

Indicative POC results, to be proven on Vena's own data in a pilot: SLA compliance 82% → 97%,
first-time-fix 78% → 90%, dispatch time from fifteen minutes to under thirty seconds. Cost avoidance
is computed as **minutes of asset downtime avoided multiplied by tariff or availability value**, and
expressed in rupees — not as a borrowed headline figure.

## How it maps to the Vena proposal

The work-order generation described in §10, the priority classification and alarm correlation in §11,
and the long-travel inverter case study in §13 are all demonstrated by Agents 1 through 3 and the
correlation engine. The §15 POC deliverables — the renewable data model, sample alarms, AI
understanding, the dispatch and rescheduling engines, the technician mobile interface, and the
dispatcher and executive dashboards — are all in the package. Predictive maintenance (§12) is the
named future phase.

## The pilot

Connect one plant's live SCADA stream; switch on the production LLM understanding and drive-time
routing; wire the impact to live kW telemetry; and measure the before-and-after against Vena's own
baseline over six to eight weeks. Production then extends to multi-plant rollout, EAM integration, a
durable event bus and executive analytics, with predictive maintenance as the next horizon.

*Demo note: scope to plant `SOLAR-APAC-01`, open the P1 inverter ticket, and run the loop —
understand, dispatch, decline-and-reassign, inject emergency, incidents, metrics — using the
85-km-to-12-km and five-hours-to-under-two narrative as the spine.*
