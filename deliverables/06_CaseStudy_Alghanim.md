# Case Study — Alghanim (Facility Management)

**FieldMind AI · Facilities Ops** — turning a helpdesk, CAFM or BMS ticket into a fast, SLA-aware,
life-safety-aware field response.

*Prepared by Motiveminds Consulting Pvt. Ltd. Company and market specifics below should be confirmed
against a current source before external use.*

---

## The operator

Alghanim's facility-management business maintains some of Kuwait's most critical and visible
buildings — Al Razi Hospital (the country's largest orthopedic hospital), the Sheikh Abdullah Al
Salem Cultural Centre, the Audi showroom, and commercial properties. Its scope is the full mechanical
and electrical estate: HVAC, electrical, plumbing, building-management systems, fire and life-safety,
and lifts, on modern CAFM and EAM foundations. FieldMind does not replace that stack; it adds the AI
decision layer above it.

## What makes this market distinctive

Three structural facts shape where the value sits, and they are worth stating plainly because they
change which benefit leads.

Cooling dominates. In the region, air-conditioning is the majority of energy use, and the Kuwaiti
summer drives demand spikes that overload technicians and put SLAs at risk. HVAC is the centre of
gravity for both prioritisation and dispatch — it is where volume and urgency concentrate.

Certified labour is the binding constraint. There is a structural shortage of trained HVAC,
electrical and plumbing technicians; providers lean on expatriate labour under localisation pressure,
and training a single HVAC technician takes months. When the scarce resource is the certified
engineer, the highest-value thing a system can do is **deploy each one as well as possible** — which
is precisely what intelligent dispatch and high first-time-fix deliver.

And contracts are moving to performance-based SLAs with penalties, with clients increasingly asking
for energy and sustainability reporting. Provable compliance and live visibility are shifting from
nice-to-have to table stakes.

The impact, in this setting, is not comfort. At Al Razi it is operating theatres, radiology and
imaging, and post-surgical recovery — a cooling failure is a clinical and equipment risk.

## What FieldMind changes

FieldMind runs as the **facilities domain pack**: buildings as zones; helpdesk, CAFM and BMS as
intake channels; and a taxonomy spanning HVAC, electrical, plumbing, BMS, fire and life-safety, and
lifts.

A ticket such as *"AC not cooling in Ward 3, temperature rising, patients affected"* becomes, through
**Agent 1**, a structured P1 in seconds — *HVAC — Cooling Failure*, requiring HVAC and chiller
certification, with a compressor and filter pre-listed, the **hospital-tier fifteen-minute response
SLA pulled from the policy table**, and impact framed as occupants affected with life-safety flagged.
**Agent 2** keeps only the chiller-certified engineers at that building and ranks the nearest inside
the SLA, with a reason. **Agent 3** absorbs disruption: a fire, lift-entrapment or chiller emergency
re-plans into ranked trade-offs to approve, and a decline auto-reassigns to the next engineer. And
**correlation** collapses the flood of "no cooling" tickets a chiller trip generates across floors
into a **single incident with one crew**, instead of a dozen separate dispatches.

Fault coverage includes fire and life-safety alarms and lift entrapment — both treated as P1 — along
with HVAC, electrical power failure, plumbing leaks and BMS faults, so the demonstration reflects the
real spread of a facilities desk, not just cooling.

## The flagship scenario, before and after

"AC not cooling in Ward 3," Al Razi Hospital, a summer afternoon.

| Step | Today | With FieldMind |
|---|---|---|
| Triage | helpdesk logs it; dispatcher reads and prioritises | **P1 in seconds**, with the drivers behind the priority |
| Impact | unclear how critical a ward is | **heat-critical zones — theatres, imaging, recovery; life-safety: yes** |
| SLA | generic | **hospital-tier 15-minute response, from the policy table** |
| Assignment | risk of an uncertified or wrong technician | only **chiller-certified** engineers qualify; nearest inside SLA ranked first |
| Floods | chiller trip → dozens of "no cooling" tickets | **one incident, one crew** |
| Disruption | manual re-juggling | decline → auto-reassign; fire/lift emergency → ranked re-plan |

## Why it matters to Alghanim

Because certified labour is the constraint, the headline benefit is **utilisation and first-time-fix
of scarce engineers** — sending the right qualified person, prepared with the right parts, on the
first visit, and never wasting a chiller specialist on a job the system could have routed better. The
second benefit follows the contracts: SLA-aware prioritisation and rescheduling directly reduce
penalty exposure, and the decision audit trail is the compliance evidence those performance contracts
increasingly demand. The third is seasonal resilience — when the summer surge hits, instant
prioritisation and dispatch keep the desk moving, and predictive capacity planning is the natural
next phase.

Indicative POC results, to be proven on Alghanim's own data in a pilot: SLA compliance 82% → 97%,
first-time-fix 78% → 90%, dispatch time from fifteen minutes to under thirty seconds. Cost avoidance
is computed as **after-hours callouts and repeat visits avoided multiplied by Alghanim's rate, plus
SLA penalties avoided**, expressed in Kuwaiti dinar — not a borrowed figure.

## How it maps to the Alghanim proposal

| Proposal challenge | FieldMind capability | Status |
|---|---|---|
| 1 — Manual work-order prioritisation | Agent 1 — Understanding | ✅ Built |
| 2 — Manual technician assignment | Agent 2 — Dispatch | ✅ Built |
| 3 — Dynamic schedule changes | Agent 3 — Reschedule + auto-reassign | ✅ Built |
| 4 — Limited operational visibility | Dashboards + audit trail | ✅ Built |
| 5 — Peak seasonal (HVAC) demand | Instant prioritisation today; predictive capacity | 🟡 Future phase |

Where the proposal positions FieldMind against the existing CAFM/EAM, the mapping is direct:
work-order creation gains AI understanding, the helpdesk gains AI prioritisation, asset management
gains intelligent dispatch, preventive maintenance gains dynamic rescheduling, reporting gains AI
decision support, and the dashboards gain real-time optimisation.

## The pilot

Connect one building portfolio's CAFM, BMS and helpdesk feeds; switch on the production LLM
understanding (Arabic and English) and drive-time routing; wire impact to live BMS occupancy; load
the SLA matrix from Alghanim's actual contracts; and measure before-and-after over six to eight
weeks. Production then extends to multi-building rollout, EAM integration, durable infrastructure and
executive analytics — with predictive HVAC capacity planning for the summer surge as the next
horizon.

*Demo note: scope to building `KW-HOSP-RAZI`, open the P1 HVAC — Cooling Failure at Al Razi Hospital,
and run the loop — understand, dispatch, decline-and-reassign, inject a fire or chiller emergency,
incidents, metrics — leading with the life-safety framing and the fifteen-minute SLA.*
