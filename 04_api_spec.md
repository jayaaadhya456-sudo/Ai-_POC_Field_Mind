# API Specification — FieldMind AI

Base URL `/api/v1` · Auth `Authorization: Bearer <JWT>` (except `/auth/login`) · JSON · times UTC ISO-8601 · Pydantic-validated (422 on validation error).

---

## 1. Conventions
- **Idempotency:** `POST /work-orders` and `POST /assignments` honor header `Idempotency-Key`.
- **Errors:** `{ "error": { "code", "message", "details" } }`.
- **Pagination:** `?limit=&cursor=` where listed.

---

## 2. Auth
### `POST /auth/login`
Req `{ "email", "password" }` → `200 { "access_token", "role", "expires_in": 3600 }`.

---

## 3. Work orders & Agent 1
### `POST /work-orders`
Req `{ "site_id", "source_channel", "raw_text" }` → `201 { "work_order_id", "status": "received" }`.
### `POST /work-orders/{id}/understand`
Runs Agent 1. → `200` Understanding contract (§7.1). Sets status `understood` or `triage`. `?force=true` re-runs.
### `GET /work-orders/{id}` → full WO incl. `understanding`.
### `GET /work-orders?status=&zone=&limit=&cursor=` → queue list.

## 4. Agent 2 — dispatch
### `POST /work-orders/{id}/dispatch`
Req `{ "weight_profile": "default|sla_first|travel_first" }` (optional). → `200` Dispatch Recommendation (§7.2). Recommends, does not assign. `409` if WO not `understood`. Empty `recommendations` + `infeasible_reason` if filter eliminated all (WO → triage).
### `POST /assignments`
Req `{ "work_order_id", "technician_id", "scheduled_start", "is_override": false }`. Acquires `lock:tech:{id}`, validates free slot, persists `proposed`, notifies technician, writes audit. → `201 { "assignment_id", "state": "proposed" }`. `409` if slot taken (re-dispatch).
### `PATCH /assignments/{id}/status`
Req `{ "to_state": "notified|accepted|en_route|on_site|completed|declined|cancelled" }`. Enforces legal transitions; `declined`/`no_ack` publish a disruption event. → `200` / `409` illegal.

## 5. Agent 3 — rescheduling
### `POST /events/disruption`
Req `{ "type", "technician_id?", "work_order_id?", "impact_level", "payload?" }` → `201 { "event_id" }`, publishes on `events:disruption`.
### `POST /reschedule` Req `{ "event_id" }` → `200` Reschedule Options (§7.3).
### `POST /reschedule/{run_id}/apply` Req `{ "option_index" }` → `200 { "applied_option", "assignments_changed" }`.

## 6. Supporting
- `GET /technicians?zone=&available=true` — roster with skills/location/load.
- `GET /schedule?zone=&date=` — live board.
- `GET /dashboard/metrics` — KPI tiles incl. truck-roll cost saved.
- `POST /outcomes` — `{ "assignment_id","first_time_fix","actual_duration_mins","sla_met","customer_rating" }`.
- `GET /incidents` — correlated parent incidents (mass-outage view).

---

## 7. Inter-agent data contracts

Validate with shared Pydantic models so a change breaks builds loudly.

### 7.1 Understanding contract (Agent 1 → Agent 2)
```json
{
  "work_order_id": "uuid",
  "source_channel": "web",
  "language_detected": "de-DE",
  "understanding": {
    "issue_type":      { "value": "Connectivity – FTTH LOS Fault", "taxonomy_id": "CONN.OPT.LOS", "confidence": 0.94 },
    "root_cause_candidates": [
        { "value": "Fibre break", "confidence": 0.55 },
        { "value": "ONT optical failure", "confidence": 0.30 },
        { "value": "Power failure", "confidence": 0.10 }
    ],
    "priority":        { "value": "P1", "confidence": 0.90, "drivers": ["full_outage","repeat_fault_30d","wfh"] },
    "sla_target":      { "response_mins": 240, "restore_mins": 1440 },
    "required_skills": [ { "code": "FTTH_CERTIFIED", "confidence": 0.95 }, { "code": "OTDR", "confidence": 0.88 } ],
    "est_duration_min":{ "value": 105, "range": [90,120], "confidence": 0.79 },
    "spare_parts":     [ { "code": "FPC-SC-2M", "confidence": 0.85 }, { "code": "ONT-XG-440", "confidence": 0.72 } ],
    "network_impact":  { "estimated_customers_affected": 350, "enterprise_customers": 12,
                         "tower_backhaul_impacted": true, "revenue_risk": "high" },
    "repeat_failure_probability": 0.82,
    "dispatch_readiness": { "score": 0.86, "blockers": [] },
    "flags": ["repeat_issue_2x_30d","escalation_candidate"]
  },
  "overall_confidence": 0.86,
  "routing_decision": "dispatcher_review"
}
```

### 7.2 Dispatch Recommendation contract (Agent 2 → UI)
```json
{
  "work_order_id": "uuid",
  "weight_profile": "default",
  "eligible_count": 4, "candidate_count": 11,
  "recommendations": [
    {
      "rank": 1, "technician_id": "uuid", "technician_name": "Raj K.",
      "dispatch_score": 0.8742, "eta_mins": 22, "expected_sla": "met",
      "sub_scores": { "travel_eta":0.91, "sla_risk_margin":0.88, "network_criticality":1.0,
                      "workload_balance":0.74, "performance_tech_ftf":0.95, "skill_proficiency":0.80 },
      "reason": "Closest FTTH-certified engineer with a 95% fibre first-time-fix rate; comfortably inside the restore window."
    }
  ],
  "confidence": 0.92,
  "infeasible_reason": null
}
```
`confidence` is margin-based: f(score_top − score_runner_up) gated by data completeness.

### 7.3 Reschedule Options contract (Agent 3 → UI)
```json
{
  "run_id": "uuid", "event_id": "uuid",
  "options": [
    { "index":0, "label":"Minimize SLA risk", "assignments_changed":3, "travel_saved_mins":12,
      "sla_improvement":"+2 at-risk saved", "confidence":0.88,
      "reason":"Re-routes the emergency to the nearest qualified tech and shifts two low-priority jobs later." },
    { "index":1, "label":"Minimize travel", "assignments_changed":2, "travel_saved_mins":28, "...":"..." },
    { "index":2, "label":"Balanced", "assignments_changed":2, "travel_saved_mins":18, "...":"..." }
  ]
}
```
Options are distinct solver runs under different weight profiles — genuine trade-offs.
