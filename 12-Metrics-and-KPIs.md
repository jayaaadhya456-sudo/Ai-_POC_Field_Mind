# 12 · Metrics, KPIs & ROI Model

**Product:** FieldMind AI · **Purpose:** define how we measure value, how each KPI is calculated, and a transparent ROI model with stated assumptions for GTM and business-case conversations.

> All target numbers are **benchmark-based projections** for modeling and demonstration — not measured production results. The model is intentionally conservative and fully assumption-driven so a customer can plug in their own inputs.

---

## 1. KPI Framework — three lenses

```mermaid
flowchart LR
    OPS["Operational KPIs<br/>(efficiency of the field force)"] --> VALUE
    CX["Customer KPIs<br/>(quality of experience)"] --> VALUE
    BIZ["Business KPIs<br/>(financial outcomes)"] --> VALUE
    VALUE["Value realized"]
```

---

## 2. Operational KPIs

| KPI | Definition / formula | Baseline (typical) | Target (FieldMind) | How FieldMind moves it |
|-----|----------------------|--------------------|--------------------|------------------------|
| **Technician utilization ("wrench time")** | productive on-site time ÷ paid time | 55% | **70%+** | Less travel, better sequencing, less idle |
| **Jobs per technician per day** | completed WOs ÷ active techs ÷ days | 5.1 | **6.6** (+29%) | Tighter routes, fewer repeat visits |
| **Travel time per job** | avg drive minutes per completed job | 42 min | **28 min** (−33%) | Proximity-aware, traffic-aware optimization |
| **First-Time Fix Rate (FTFR)** | jobs resolved on first visit ÷ total | 68% | **85%+** (+17 pts) | Right skill + right part + right info |
| **Repeat-visit / truck-roll rate** | repeat visits ÷ total visits | ~32% | **≤15%** | Parts prediction + skill match |
| **Average time-to-dispatch** | request → assigned | 6–20 min (manual) | **< 5 s** (auto) | Autonomous agent |
| **Dispatcher span of control** | techs managed ÷ dispatcher | 1 : 18 | **1 : 45+** | AI handles routine 80% |
| **Schedule adherence** | jobs started within window ÷ total | ~75% | **90%+** | Continuous re-optimization |
| **Overtime hours** | OT hours ÷ total hours | baseline | **−20–30%** | Workload balancing |

---

## 3. Customer KPIs

| KPI | Definition | Baseline | Target | Driver |
|-----|------------|----------|--------|--------|
| **CSAT** | post-job satisfaction (1–5 / %) | ~3.6 / 72% | **4.4 / 88%+** | Speed, ETA accuracy, first-time fix |
| **Response time** | request → first contact/assignment | hours | **seconds–minutes** | Instant triage + dispatch |
| **On-time arrival %** | arrivals within promised window | ~75% | **92%+** | Accurate ETA + re-routing |
| **SLA compliance** | WOs meeting contractual SLA ÷ total | 82% | **96%+** | SLA-breach prediction + prioritization |
| **NPS** | net promoter score | baseline | **+10–20 pts** | End-to-end experience |
| **Churn rate (service-driven)** | customers lost due to service ÷ base | baseline | **−15–25%** | Repeat-failure + sentiment recovery |
| **ETA accuracy** | predicted vs actual arrival error | ± wide | **± 10 min** | Live traffic + duration models |

---

## 4. Business KPIs

| KPI | Definition | Impact mechanism |
|-----|------------|------------------|
| **Cost per work order** | total field cost ÷ WOs | ↓ via travel/OT/repeat-roll reduction |
| **Cost savings (annual)** | sum of avoided costs | see ROI model below |
| **Revenue per technician** | revenue ÷ tech | ↑ via more jobs/day + faster install→bill |
| **Capacity unlocked (no hiring)** | extra effective capacity from utilization gain | +15 pts utilization ≈ +27% effective capacity |
| **SLA penalty avoidance** | penalties avoided | ↓ via SLA prediction |
| **Productivity increase** | output ÷ input | +25–30% composite |
| **Time-to-value** | onboarding → measurable gain | weeks (pilot) |

---

## 5. AI-specific KPIs (prove the AI works)

| KPI | What it tells us | Target |
|-----|------------------|--------|
| **AI auto-dispatch rate** | % of WOs assigned with no human touch | ≥ 80% |
| **AI recommendation acceptance** | % of recs dispatchers accept unchanged | ≥ 85% |
| **Override rate** | % overridden (and why) | ≤ 15%, trending down |
| **Classification accuracy** | issue category correct vs ground truth | ≥ 90% |
| **Duration prediction error (MAE)** | mean abs error vs actual | ≤ 15% |
| **SLA-breach prediction AUC** | model discrimination | ≥ 0.85 |
| **Explanation usefulness** | dispatcher-rated explanation quality | ≥ 4/5 |
| **Decision latency (p95)** | intake → assigned | < 5 s |

---

## 6. ROI Model (worked example — fully assumption-driven)

**Scenario:** mid-size service operation. *All inputs are editable; numbers below are illustrative.*

### Inputs (assumptions)
| Input | Value |
|-------|-------|
| Technicians | 200 |
| Working days / year | 250 |
| Fully-loaded tech cost / year | $90,000 |
| Baseline jobs / tech / day | 5.1 |
| Avg cost of a repeat truck roll | $300 |
| Baseline FTFR | 68% |
| Baseline avg travel / job | 42 min |
| Avg revenue / job | $180 |
| Annual SLA penalties (baseline) | $1.2M |

### Modeled gains
| Lever | Calculation | Annual value |
|-------|-------------|--------------|
| **Capacity unlocked (utilization +15 pts)** | 200 techs × ~27% effective capacity ≈ 54 "free" techs of output × $90k | **≈ $4.8M** value (avoided hiring / extra throughput) |
| **Fewer repeat truck rolls (FTFR 68%→85%)** | Total jobs ≈ 200×5.1×250 = 255,000. Repeat rate 32%→15% = 17 pt drop × 255,000 × $300 | **≈ $13.0M** (gross; net after fix-first effort lower — model conservatively at 40% capture ≈ **$5.2M**) |
| **Travel reduction (−33%)** | ~14 min/job × 255,000 jobs ≈ 59,500 hrs saved → reinvested into ~more jobs / less OT/fuel | **≈ $2.0–3.0M** (labor + fuel) |
| **SLA penalty avoidance (82%→96%)** | ~14 pts of penalty exposure reduced | **≈ $0.8M** |
| **Revenue uplift (more jobs/day)** | +1.5 jobs/tech/day × 200 × 250 × $180 × margin | **≈ $3–6M** revenue (margin-dependent) |

### Headline (conservative, blended)
- **Hard cost savings:** **$8–12M/year** (truck rolls + travel + OT + penalties).
- **Capacity/revenue upside:** **$3–6M/year**.
- **Platform + implementation cost:** a fraction of the above → **payback typically < 6–9 months**, **ROI multiple 5–10×** in year one for a fleet of this size.

> **In the demo**, the analytics dashboard computes the operational deltas (travel, FTFR-proxy, SLA, utilization) live on the same seeded workload (baseline vs AI), so the ROI story is grounded in the platform's own math — see [10-POC-Implementation-Plan.md](10-POC-Implementation-Plan.md) §4.

---

## 7. How each KPI is instrumented

| Source | Feeds |
|--------|-------|
| WO lifecycle events (`wo_status_history`) | time-to-dispatch, schedule adherence, on-time %, cycle time |
| GPS + Maps | travel time, ETA accuracy, utilization |
| Service reports + parts used | FTFR, repeat-visit rate, parts accuracy |
| SLA terms + completion times | SLA compliance, penalty avoidance |
| Feedback + sentiment | CSAT, NPS, churn-risk |
| AI decision log (`ai_recommendations`, `dispatch_decisions`) | auto-dispatch rate, acceptance, override rate, latency |
| `predictions_log` | model accuracy/MAE/AUC, drift |

All roll up to the **Analytics & KPI Service** → manager dashboard (FR-8.6), with the **before/after** baseline comparison toggle.

---

## 8. Leading vs lagging indicators

- **Leading (watch daily):** AI auto-dispatch rate, override rate, SLA-risk count, utilization, ETA accuracy.
- **Lagging (watch monthly):** CSAT/NPS, FTFR trend, cost per WO, churn, revenue/tech.

Improving the leading indicators is how the lagging ones move — the dashboard makes that causal chain visible.

---

*Next: [13 · GTM Presentation →](13-GTM-Presentation.md)*
