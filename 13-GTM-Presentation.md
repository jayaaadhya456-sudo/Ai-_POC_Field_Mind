# 13 · GTM Presentation (18 slides) + Case Studies

**Product:** FieldMind AI · **Format:** speaker-ready slide content. Each slide has a **headline**, the **on-slide content**, and **speaker notes**. Build these in PowerPoint/Google Slides/Gamma; this is the script + layout.

> Three illustrative **case studies** (composite, benchmark-based) are included at Slides 9–10 and expanded in the appendix at the end.

---

## Slide 1 — Title
**FieldMind AI**
*Autonomous, Explainable Dispatch for Field Service*

- Sub: "Turn your highest-leverage decision — who goes where, next — from gut-feel into AI-optimized, in seconds."
- Logo · presenter · date.

**Speaker notes:** One line: *"We make field service dispatch autonomous and explainable. Let me show you why that's worth millions."*

---

## Slide 2 — The Industry Problem
**Field service runs on one question, asked hundreds of times a day:**
> *"Which technician should go to which job, next, and in what order?"*

- Today that's answered by a human dispatcher with a whiteboard and gut feel.
- It's the single highest-leverage decision in the business — and it's made sub-optimally, every time.

**Speaker notes:** Make it visceral — picture the dispatcher with three phones and 60 jobs.

---

## Slide 3 — Current Challenges (what bad dispatch costs)
Two columns — **Symptom → Cost:**
- Wrong/under-skilled tech → repeat truck roll ($150–$600 each)
- Long travel & traffic → only ~55% "wrench time"
- Missing parts → 1 in 3 jobs fails first visit
- Missed SLAs → penalties + churn
- Unbalanced workload → burnout + overtime
- Tribal knowledge → fragile, unscalable ops

**Speaker notes:** *"Every one of these is a dispatch decision made without enough information, fast enough."*

---

## Slide 4 — Why Now (the inflection)
**Three things just became true:**
1. LLMs can finally **understand** messy human complaints and **explain** decisions.
2. Optimization (OR-Tools) + cheap real-time signals (maps/traffic/IoT) are commodity.
3. The labor shortage makes every technician-hour more precious than ever.

**Speaker notes:** *"Auto-scheduling existed before. An autonomous, explainable dispatcher did not — until now."*

---

## Slide 5 — Market Opportunity
- FSM software market: large, growing double-digits.
- The real prize: the **biggest controllable cost line** — field labor, fleet/fuel, overtime, SLA penalties, truck rolls.
- **AI-native dispatch is an emerging category** — incumbents bolt AI onto scheduling; we're AI-first.

**Speaker notes:** Anchor on *their* spend, not the software TAM.

---

## Slide 6 — Our Solution
**FieldMind AI — an AI dispatcher that works like your best dispatcher, at machine scale.**

Five-step loop (visual):
**Understand → Predict → Optimize → Explain → Adapt**

- Reads the complaint, predicts skill/parts/duration, finds the mathematically best tech, explains why, and re-optimizes continuously.
- Humans supervise; the AI handles the routine 80%.

**Speaker notes:** This is the one-slide product. Everything else supports it.

---

## Slide 7 — Product Overview (what people actually use)
Four surfaces (icons):
- **Customer:** describe issue in plain words, live ETA tracking, self-reschedule, rate.
- **Dispatcher:** live board, 1-click AI recs, "why?" explanations, override.
- **Technician:** optimized day, navigation, AI-drafted reports, parts.
- **Manager:** real-time KPIs, before/after ROI, forecasting.

**Speaker notes:** Tie each to a persona pain from Slide 3.

---

## Slide 8 — AI Differentiators (why we win)
| | Legacy FSM scheduling | **FieldMind AI** |
|---|---|---|
| Decision | Human + rules | **Autonomous AI agent** |
| Understanding | Forms/dropdowns | **NLU of plain language** |
| Optimization | Greedy / per-job | **Global, multi-constraint** |
| Transparency | Black box | **Explainable "why" + alternatives** |
| Adaptation | Static schedule | **Continuous re-optimization** |
| Learning | None | **Improves from every outcome** |

**Speaker notes:** The four words that matter: **autonomous, explainable, optimizing, learning.**

---

## Slide 9 — Real Customer Story (Case Study #1: Telecom/ISP)
**"NorthStar Telecom" — regional ISP, 400 technicians** *(composite, benchmark-based)*
- **Before:** manual dispatch, 66% FTFR, 38% repeat rolls, SLA at 80%, dispatchers maxed during outages.
- **After FieldMind:** **FTFR 85%**, repeat rolls **−55%**, **SLA 96%**, dispatcher span **3×**, mass-outage restoration coordinated automatically.
- **Result:** *~$9M annual savings; NPS +18.*

**Speaker notes:** Walk the storm-outage moment — the AI prioritizing "max customers restored per tech-hour."

---

## Slide 10 — More Proof (Case Studies #2 & #3)
**Case Study #2 — "Comfort HVAC" (heatwave peak):**
- Tripled call volume absorbed; vulnerable customers auto-prioritized; **jobs/tech/day 5.0 → 6.7**; overtime **−25%**.

**Case Study #3 — "MediCare@Home" (healthcare home services):**
- 100% credential-compliant assignments; time-critical oxygen deliveries **on-time 99%**; PHI kept in a compliant boundary; nurse continuity preserved.

**Speaker notes:** Shows breadth — same engine, three very different verticals.

---

## Slide 11 — Before vs After (the picture)
Side-by-side:
| Metric | Before | After | Δ |
|--------|--------|-------|---|
| First-time fix | 68% | 85% | +17 pts |
| Utilization | 55% | 70% | +15 pts |
| Travel/job | 42 min | 28 min | −33% |
| SLA compliance | 82% | 96% | +14 pts |
| Jobs/tech/day | 5.1 | 6.6 | +29% |
| Time to dispatch | minutes | <5 s | ~99% |

**Speaker notes:** Leave this up during questions.

---

## Slide 12 — System Architecture (the credibility slide)
Simplified diagram (from [03-System-Architecture.md](03-System-Architecture.md)):
- Experience plane (web/mobile/customer) → API gateway → microservices → **Intelligence plane (Agent + ML + OR-Tools + RAG)** → data + integrations (Maps/Weather/CRM/ERP/IoT).
- Callout: *"Cloud-native, secure, model-agnostic, integrates with your CRM/ERP."*

**Speaker notes:** For technical buyers — show it's enterprise-grade, not a toy.

---

## Slide 13 — Key Features (checklist)
- Conversational intake (NLU) · AI auto-dispatch · multi-constraint optimization
- Explainable AI ("why this tech?") · continuous re-optimization
- Predictive models (duration, SLA-breach, demand, failure)
- Live customer tracking · technician mobile + AI reports
- Manager analytics + before/after ROI · configurable autonomy + vertical packs

**Speaker notes:** Don't read all — pick the 3 that match the prospect's top pain.

---

## Slide 14 — ROI Analysis
For a **200-technician** fleet *(assumptions on slide footnote)*:
- **$8–12M/yr** hard savings (truck rolls + travel + OT + SLA penalties)
- **$3–6M/yr** capacity/revenue upside
- **Payback < 6–9 months**, **5–10× year-1 ROI**

**Speaker notes:** Offer to build it live with *their* inputs — see [12-Metrics-and-KPIs.md](12-Metrics-and-KPIs.md).

---

## Slide 15 — Demo Walkthrough
**One sentence → optimal explained assignment → live re-route under pressure → ROI.**
- (Run the live demo here, or play the recorded version — see [11-Demo-Flow-and-Customer-Journey.md](11-Demo-Flow-and-Customer-Journey.md).)

**Speaker notes:** This is where you *show*, not tell. Climax = the dual-disruption scene.

---

## Slide 16 — Competitive Advantage
**Why FieldMind beats "AI features bolted onto legacy FSM":**
- **AI-native, agentic core** (not a rules add-on).
- **Explainability** earns dispatcher trust → real adoption (the #1 reason AI dispatch fails).
- **Hybrid intelligence**: LLM for language/judgment + OR-Tools for math + ML for prediction — each best-in-class.
- **Vertical-configurable**, model-agnostic, and a **learning loop** that compounds.

**Speaker notes:** Adoption is the moat — explainability is how you get it.

---

## Slide 17 — Pricing Model
**Land-and-expand, value-aligned:**
- **Per-technician/month** platform subscription (tiered: Core / Pro / Enterprise).
- **Per-dispatch / usage** option for variable-volume operations.
- **Outcome-based** add-on (share of verified savings) for confident accounts.
- **POC → Pilot → Rollout:** fixed-fee POC, paid 60–90 day pilot (1 region), enterprise agreement on success.

**Speaker notes:** Lead with per-tech/month (predictable); offer outcome-based to de-risk for skeptics.

---

## Slide 18 — Roadmap & Call to Action
**Roadmap (teaser):** Digital twin · IoT predictive maintenance · voice technician copilot · AR remote assist · drone inspections (see [14-Future-Roadmap.md](14-Future-Roadmap.md)).

**Call to action:**
> *"Let's run a 60-day pilot on one of your regions. You'll see the before/after numbers on your own data."*

**Speaker notes:** Always close on a concrete next step — the pilot.

---

## Appendix — Case Studies (expanded)

### CS-1 · NorthStar Telecom (Telecom / ISP) — *composite, benchmark-based*
- **Profile:** Regional ISP, 400 field techs, 12 metros, heavy outage + install mix.
- **Pain:** Mass outages overwhelmed dispatchers; FIFO restoration; 38% repeat rolls from no-part/skill-mismatch; SLA penalties on B2B contracts.
- **What FieldMind changed:** autonomous triage + assignment; storm mode optimizing "customers restored per tech-hour"; parts-aware assignment; explainability built dispatcher trust in 3 weeks.
- **Outcomes (modeled):** FTFR 66%→85%; repeat rolls −55%; SLA 80%→96%; dispatcher span 3×; **~$9M/yr** savings; NPS +18.

### CS-2 · Comfort HVAC (HVAC Maintenance) — *composite*
- **Profile:** 150 techs, seasonal demand, residential + light commercial.
- **Pain:** Heatwaves tripled volume; chaos; overtime spikes; vulnerable customers waiting too long.
- **What FieldMind changed:** demand forecast + surge mode; vulnerable-customer prioritization; tight geographic clustering; honest ETAs.
- **Outcomes (modeled):** jobs/tech/day 5.0→6.7; overtime −25%; CSAT +0.7; PM backlog cleared using idle slack.

### CS-3 · MediCare@Home (Healthcare Home Services) — *composite*
- **Profile:** 220 clinicians/drivers, time-critical equipment + nursing visits.
- **Pain:** Credential compliance, time-critical deadlines, PHI sensitivity, continuity of care.
- **What FieldMind changed:** hard credential constraints; deadline-pinned optimization; private/compliant AI boundary for PHI; continuity preference.
- **Outcomes (modeled):** 100% credential-compliant assignments; on-time critical deliveries 99%; clinician continuity +30%; zero compliance incidents.

> **Disclosure for GTM use:** these are illustrative composites built from industry benchmarks for a POC/demo. Replace with named references and audited results as pilots complete.

---

*Next: [14 · Future Roadmap →](14-Future-Roadmap.md)*
