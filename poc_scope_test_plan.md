# POC Scope & Test Plan — FieldMind AI

---

## 1. Scope

### In scope
All three agents end to end on synthetic data (single tenant); telecom fault set (fiber cut/LOS, broadband outage, ONT failure, MPLS link down, router failure, tower alarm, installation); multi-language intake (German/French/English); telecom skill taxonomy; network-impact analysis; network-criticality scoring; technology-specific FTF; dispatch-readiness; NOC alarm correlation + mass-outage detection on synthetic alarms; predictive SLA-breach surfacing (rule-based); dispatcher dashboard + technician PWA; decision audit + outcomes capture.

### Out of scope (see `10`)
Real OSS/BSS/NOC/CRM integrations; fleet-wide batch optimization at production scale (POC uses per-job dispatch; CP-SAT path present, exercised on the affected slice in Agent 3); trained ML models for SLA-risk/duration; native mobile apps; multi-tenant admin; SSO; durable streaming bus; predictive maintenance; multi-crew dispatch; learned weight auto-tuning; territory micro-optimization; weather intelligence.

### Scale (POC)
~50 technicians, 5 zones, ~5,000 synthetic work orders, dispatch decision < 30 s, dataset reproducible from `seed.py`.

---

## 2. Acceptance criteria

| ID | Criterion | Pass condition |
|----|-----------|----------------|
| AC-1 | Agent 1 structures intake | 100% of seed WOs return a schema-valid Understanding contract |
| AC-2 | Multi-language | DE/FR/EN classified to correct issue type on the labeled set |
| AC-3 | Compliance fields by rule | SLA target always from `sla_policies`, never the LLM |
| AC-4 | Network impact + readiness | Both populated; readiness blockers reflect real gaps |
| AC-5 | Feasibility filter | No recommendation is ever uncertified / out-of-zone / off-shift |
| AC-6 | Criticality tie-break | Between two P1s, higher-tier customer wins, all else equal |
| AC-7 | Tech-specific FTF | Fiber job prefers the higher fibre-FTF tech, all else equal |
| AC-8 | Explainability grounded | Explanation matches the actual top sub-scores |
| AC-9 | Margin confidence | Near-tie < clear-winner |
| AC-10 | Infeasible handling | Zero-candidate WO → `infeasible_reason` + triage, no crash |
| AC-11 | No double-booking | Concurrent confirms on one slot: exactly one wins, other `409` |
| AC-12 | Disruption → options | Emergency → 2–3 distinct options; apply updates the board |
| AC-13 | Alarm correlation | Co-located/co-timed tickets + alarms group under one `parent_incident_id` + major incident |
| AC-14 | Determinism | Same seed + input ⇒ identical decision across runs |
| AC-15 | Time correctness | WO near a shift boundary scheduled correctly regardless of server locale |
| AC-16 | KPIs | Dashboard shows before/after hitting `01` targets incl. truck-roll cost saved |

---

## 3. Test cases

### Unit (pytest)
`test_constraints_*` (skill/zone/shift/parts ± ); `test_scoring_*` (sub-scores in [0,1]; weights sum to 1.0; criticality tie-break; tech-FTF selection); `test_solve_*` (Hungarian max-score; deterministic tie-break; empty → infeasible); `test_sla_risk_*` (boundaries slack 61/60/0/−1); `test_state_machine_*` (legal pass; illegal `409`; decline emits event); `test_llm_validate_*` (malformed → retry → triage, mocked SDK); `test_confidence_*`; `test_correlation_*` (grouping logic).

### Integration
`test_agent1_contract` (valid contract per language; network-impact/root-cause/readiness present; compliance from rules); `test_agent2_flow` (understood → recommendations → confirm → locked assignment → audit); `test_agent3_flow` (emergency → distinct options → apply → board changed); `test_idempotency`; `test_maps_cache` (Redis hit; API-error → haversine).

### Bug-guard (map 1:1 to `06 §3`)
| Rule | Test |
|------|------|
| Time zones (#1) | `test_shift_boundary_utc` (non-UTC server locale) |
| LLM JSON / no prefill (#2) | `test_no_prefill_used`, `test_invalid_json_routes_triage` |
| Infeasibility (#3) | `test_empty_candidates_no_crash` |
| Determinism (#4) | `test_repeat_run_identical` |
| Double-booking (#5) | `test_concurrent_confirm_one_winner` |
| Maps quota (#6) | `test_maps_error_fallback` |
| Idempotency (#7) | `test_idempotency` |
| State machine (#8) | `test_illegal_transition_409` |
| Weights (#10) | `test_weights_sum_to_one_or_refuse_start` |

### Non-functional
Dispatch latency < 30 s (target < 2 s with cached ETAs); Agent 1 extraction p95 recorded; 200 WOs through Agent 1 + Agent 2 without errors.

---

## 4. Demo script

1. **Intake.** A German residential WO ("Internet aus, rotes Licht am Glasfaser-Kästchen, zweites Mal diesen Monat"). Show the queue.
2. **Agent 1.** Review console: structured fields with confidences, P1 + drivers, ranked root causes, FTTH/OTDR skills, parts, repeat-failure 0.82, **network impact** (≈350 affected, 12 enterprise, backhaul risk), **dispatch-readiness**, SLA from policy. Confirm.
3. **Agent 2.** Dispatch: feasibility narrows 11→4; ranked picks with sub-scores (incl. criticality, fibre-FTF) and a grounded reason. Confirm the top tech; slot locks.
4. **Mass outage.** Inject a fiber backbone cut → multiple synthetic tickets + alarms in one zone. Open **Incidents**: they correlate under one parent incident ("dispatch once, not 50 times").
5. **Disruption.** Inject an emergency MPLS-down for a banking (P1) customer; the detector fires.
6. **Agent 3.** Three options (min SLA risk / min travel / balanced) with travel saved, SLA improvement, jobs changed, narration. Apply "min SLA risk"; board re-optimizes; technicians re-notified.
7. **KPIs.** Before/after, led by truck-roll cost saved (€/month).
8. **Compliance.** Open the last dispatch's audit entry (inputs, scores, choice, action) and note the always-present override path.

---

## 5. Exit criteria
All acceptance criteria pass; the demo script runs clean twice on a fresh `docker compose up` + `seed.py`; bug-guard tests green in CI.
