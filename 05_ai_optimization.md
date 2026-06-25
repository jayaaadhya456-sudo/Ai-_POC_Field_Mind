# AI & Optimization Design — FieldMind AI

The dividing line is absolute: **Claude handles language; the optimizer handles decisions.**

---

## 1. LLM usage map

| Where | Model | Job | Mode |
|-------|-------|-----|------|
| Agent 1 extraction | `claude-sonnet-4-6` | Raw WO → structured understanding | Structured output (tool/JSON schema) |
| Agent 1 fast path | `claude-haiku-4-5-20251001` | Language detect, dedup hints | Structured output |
| Agent 2 explanation | `claude-haiku-4-5-20251001` | Narrate the solver's choice | Text, no preamble |
| Agent 3 explanation | `claude-sonnet-4-6` | Narrate each Pareto option | Text, no preamble |

**Critical SDK rule (prevents a real bug):** on Sonnet 4.6, prefilling an assistant message returns `400`. Do **not** force JSON via prefill. Use tool/structured output, validate with Pydantic. For explanations, instruct "Respond directly without preamble."

### 1.1 SDK pattern (extraction)
```python
import anthropic
client = anthropic.Anthropic()  # ANTHROPIC_API_KEY from env

TOOL = { "name":"emit_understanding", "description":"Return the structured understanding.",
  "input_schema": { "type":"object", "properties": {
      "issue_type":{"type":"object"},
      "root_cause_candidates":{"type":"array","items":{"type":"object","properties":{
          "value":{"type":"string"},"confidence":{"type":"number"}}}},
      "priority":{"type":"object","properties":{
          "value":{"type":"string","enum":["P1","P2","P3","P4"]},
          "confidence":{"type":"number"},"drivers":{"type":"array","items":{"type":"string"}}}},
      "required_skills":{"type":"array"}, "est_duration_min":{"type":"object"},
      "spare_parts":{"type":"array"}, "network_impact":{"type":"object"},
      "repeat_failure_probability":{"type":"number"}, "flags":{"type":"array"}
    }, "required":["issue_type","priority","required_skills","est_duration_min"] } }

resp = client.messages.create(
    model="claude-sonnet-4-6", max_tokens=1200, system=SYSTEM_PROMPT,
    tools=[TOOL], tool_choice={"type":"tool","name":"emit_understanding"},
    messages=[{"role":"user","content": USER_PROMPT}])  # raw WO + RAG context
block = next(b for b in resp.content if b.type=="tool_use")
understanding = block.input         # validate with Pydantic before persisting
```
On validation failure: retry once, then route to `human_triage`. Never feed an unvalidated dict to the optimizer.

---

## 2. Agent 1 prompting & enrichment

### 2.1 System prompt (skeleton)
```
You are a telecom field-service work-order analyst. Given a customer's raw request
(any language) plus retrieved context (similar resolved tickets, equipment on
account, the skills taxonomy, the parts catalog, downstream-customer counts),
call emit_understanding.
Rules:
- Map issue_type and required_skills ONLY to codes present in the provided context.
- root_cause_candidates: rank 2–4 plausible causes with confidences summing ~1.0.
- priority reflects impact + repeat-fault + dependency; do NOT inflate on the word "urgent".
- network_impact: estimate customers/enterprise affected and backhaul risk from the
  site's downstream-customer count and equipment role.
- Every field carries confidence in [0,1]; lower it when the text is thin/ambiguous.
- Respond only via the tool. No commentary.
```

### 2.2 RAG grounding
Embed `raw_text`; retrieve top-k from `historical_tickets` (zone/category filtered) and matching `skills_catalog` entries; inject as context. Grounds duration/parts in precedent and constrains skill codes.

### 2.3 Deterministic reconciliation (rules, after the LLM)
- **SLA target** from `sla_policies` by (tier, priority) — never from the LLM.
- **Regulatory/vulnerable-customer overrides** by rule.
- **Repeat-fault flag** from `work_orders` history.
- **dispatch_readiness** computed: penalize missing parts on any van, missing certified skill in the zone, missing location, low overall confidence; expose `blockers`.

---

## 3. The optimization engine (deterministic)

One module `optimizer/` serves Agents 2 and 3. No network/LLM inside; fixed seed.

### 3.1 Feasibility filter (hard constraints — binary)
Eligible only if ALL hold: holds every required certified skill; in the WO's zone; on shift with a free slot; carries each recommended part (or procurable before SLA — POC: van-only, else flag). Zero eligible → `infeasible_reason` + `human_triage`. Never relax a hard constraint.

### 3.2 Soft-objective scoring (over eligible techs)
Each objective normalized to `[0,1]` (1=best), combined with the active profile.
```python
DEFAULT_WEIGHTS = {
  "travel_eta":            0.28,   # 1 - eta/eta_max
  "sla_risk_margin":       0.24,   # slack/slack_max, clipped
  "network_criticality":   0.16,   # criticality_weights[customer.tier]
  "workload_balance":      0.14,   # 1 - load/cap
  "performance_tech_ftf":  0.13,   # tech_ftf[job_category] or ftf_rate fallback
  "skill_proficiency":     0.05,   # mean proficiency of required skills / 5
}
SLA_FIRST    = {**DEFAULT_WEIGHTS, "sla_risk_margin":0.42, "travel_eta":0.14}
TRAVEL_FIRST = {**DEFAULT_WEIGHTS, "travel_eta":0.48, "sla_risk_margin":0.14}

def score(tech, wo, weights):
    s = subscores(tech, wo)                  # dict objective -> [0,1]
    return round(sum(weights[k]*s[k] for k in weights), 4), s
```
Weights are tenant/job-type configurable and **must sum to 1.0** (assert on load). `network_criticality` lets the optimizer choose between two P1s (Hospital > Bank > Gov > Enterprise > Premium > Residential). `performance_tech_ftf` uses the technology-specific FTF for the job's category.

### 3.3 SLA-risk margin (POC = rule, prod = model)
```python
slack = sla_restore_deadline - (now + eta + est_duration)   # minutes
level = "SAFE" if slack>60 else ("AT_RISK" if slack>=0 else "BREACH")
sla_risk_margin = clip(slack/SLACK_MAX, 0, 1)
```

### 3.4 Assignment / selection
- POC (per-job, Agent 2): pick max score; ranking = sorted scores.
- Batch (Agent 3, production): cost matrix `1 − score` (infeasible = large M), solve with `scipy.optimize.linear_sum_assignment`, or OR-Tools CP-SAT when time-window/capacity constraints apply. Fixed seed; tie-break by `technician_id`.

### 3.5 Agent 3 — distinct options
Re-run the affected slice under `SLA_FIRST`, `TRAVEL_FIRST`, `DEFAULT_WEIGHTS`; dedupe identical solutions; present the remaining 2–3 as labeled trade-offs.

---

## 4. Confidence (defined, not guessed)
- **Agent 1, per field:** `w1·self_consistency + w2·catalog_validation + w3·source_completeness` (self_consistency = agreement across N=3 samples; catalog_validation = code exists?; completeness = input richness). `overall_confidence` = min of compliance-critical fields.
- **Agent 2/3:** `clip(α·(score_top − score_runner_up)/score_top + β·data_completeness, 0, 1)`.

Routing thresholds (configurable): `≥0.90 auto_proceed`; `0.70–0.90 dispatcher_review`; `<0.70 human_triage`. Start high (most reviewed), lower as field-validated accuracy proves out — also the AI Act human-oversight evidence.

---

## 5. Explainability
The explanation prompt receives the chosen technician/option and its **actual sub-scores and constraint results**, and phrases them. Because it narrates computed facts, it cannot fabricate. (System: "Explain the dispatch decision in 1–2 sentences from the given scores; state the real reasons; do not invent; respond directly without preamble.")

---

## 6. NOC alarm correlation (scoped for the POC, synthetic data)
A correlation step groups work orders and `network_alarms` by **zone + time window + topology** to detect mass outages. When ≥N tickets and a matching alarm cluster co-occur, it sets a shared `parent_incident_id`, raises a "major incident", and boosts root-cause confidence on the linked tickets (ticket + alarm = higher root-cause confidence). This is demonstrated on synthetic alarms; production replaces the feed with a real OSS/NMS integration (schema unchanged). See `10` for scope.

---

## 7. LangGraph topology
- **Agent 1:** `enrich → detect_language → rag_retrieve → llm_extract → validate → reconcile_rules → network_impact → dispatch_readiness → score_confidence → correlate_alarms → route`.
- **Agent 2:** `load_candidates → feasibility_filter → maps_eta → score → select → llm_explain → persist`.
- **Agent 3:** `load_affected → run_profiles → dedupe_options → llm_explain_each → return`.
Only `maps_eta`, `rag_retrieve`, `llm_*`, `correlate_alarms`, and `persist` do I/O — everything else is a pure function, easily unit-tested with mocks.

---

## 8. Cost & latency
Scoring in the solver → dispatch is sub-second and effectively free; only the short Haiku explanation costs tokens. Agent 1 extraction (Sonnet, ~1.2k output tokens) is the main LLM cost. Batch explanation calls where possible (Batch API ~50% off). Pricing reference: Sonnet 4.6 $3/$15 per Mtok in/out; Haiku 4.5 $1/$5.
