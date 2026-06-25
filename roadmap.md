# Roadmap & Deferred Scope — FieldMind AI

This document records what is deliberately **out** of the POC and why, so the client sees a considered product roadmap rather than a list of missing features. The guiding principle: the POC proves the three-agent thesis with telecom authenticity; it does not try to be a complete production platform.

---

## 1. In the POC (for reference)
Three agents end to end; telecom skill taxonomy; network-impact analysis; network-criticality scoring; technology-specific FTF; dispatch-readiness; NOC alarm correlation + mass-outage detection (synthetic alarms); rule-based predictive SLA-breach surfacing; dispatcher dashboard + technician PWA; decision audit + outcomes capture; truck-roll cost-saved KPI.

---

## 2. Near-term roadmap (next phase after POC)

| Item | Why deferred | What it needs |
|------|--------------|---------------|
| Real NOC/OSS alarm feed | POC proves the correlation logic on synthetic alarms; the real feed is an integration project | Connectors to Nokia/Ericsson/Huawei OSS, SolarWinds/Zabbix/Grafana; schema is unchanged |
| Trained SLA-breach & duration models | POC uses defensible rule-based heuristics; ML needs labeled history | Outcomes data accumulated over a pilot; feature pipeline |
| Outcomes → weight auto-tuning | Data is captured in POC; closing the loop is a later step | Nightly batch; technician success scoring |
| Skills freshness (cert expiry, last-performed) | Data fields exist (`cert_expiry`, `last_performed`); scoring impact is minor | A freshness multiplier on skill proficiency |
| Technician fatigue score (EU working-time, duty of care) | Self-contained soft objective; reinforces the EU compliance story | Hours/jobs/consecutive-days inputs; one sub-score |
| Durable event bus | Redis pub/sub is fine for POC scale | Azure Service Bus / Kafka |

---

## 3. Production / enterprise version

| Item | Why it's a bigger effort |
|------|--------------------------|
| Fleet-wide batch optimization | Moves from per-job greedy to global CP-SAT scheduling across the board at scale |
| Multi-tech crew dispatch (`required_crew_size`) | Team scheduling with synchronization constraints — a substantial optimizer change; add the data field now so the model isn't blind |
| Predictive maintenance agent | A different product (network assurance on telemetry: fiber degradation, battery/router failure) — multi-quarter, needs sensor data |
| Weather intelligence | Real but secondary; a live weather API adds an external failure surface; affects ETA/duration/SLA |
| Territory micro-optimization (sub-zone/cluster) | Refinement of zone handling; meaningful travel savings but not POC-critical |
| Multi-tenant + SSO + real CRM (Salesforce FS / SAP FSM) integration | Platform/enterprise concerns beyond a single-tenant POC |
| Executive AI copilot | Appealing but not telecom-specific, and open NL-over-data is demo-risky (hallucination in front of a client); if built, constrain to canned questions with deterministic data behind them |

---

## 4. Positioning guidance
Demo **three live agents** plus the alarm-correlation layer. In the deck, present a platform whose further capabilities (real NOC integration, predictive maintenance, multi-crew, copilot) are **named roadmap** with the rationale above. This is honest, survives a technical buyer's scrutiny, and still reads as a complete AI-powered field-service platform — without over-promising features that aren't built.

The discipline that matters most: a flawless three-agent demo beats a shaky five-agent one. Protect the core; stage the rest.
