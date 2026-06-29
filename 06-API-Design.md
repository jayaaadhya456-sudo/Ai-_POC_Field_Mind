# 06 · API Design

**Product:** FieldMind AI · **Style:** RESTful JSON over HTTPS, OpenAPI 3.1, FastAPI-implemented. Real-time updates via **WebSocket**. Auth via **OAuth2/OIDC + JWT**; scopes per persona (RBAC).

Conventions:
- Base path: `/api/v1`
- Auth: `Authorization: Bearer <jwt>`
- IDs: UUID. Timestamps: ISO-8601 UTC.
- Errors: RFC-7807 problem+json (`type`, `title`, `status`, `detail`, `instance`).
- Idempotency: mutating calls accept `Idempotency-Key` header (NFR-R2).
- Pagination: `?limit=&cursor=`. Filtering via query params.

---

## 1. API map by persona

```mermaid
flowchart LR
    subgraph Customer
      C1["POST /requests"]
      C2["GET /requests/:id/status"]
      C3["GET /work-orders/:id/track"]
      C4["POST /work-orders/:id/feedback"]
      C5["POST /work-orders/:id/reschedule"]
    end
    subgraph Dispatcher
      D1["GET /dispatch/queue"]
      D2["GET /work-orders/:id/recommendation"]
      D3["POST /work-orders/:id/assign"]
      D4["POST /work-orders/:id/override"]
      D5["GET /dispatch/sla-risks"]
      D6["POST /assistant/query"]
    end
    subgraph Technician
      T1["GET /technicians/me/jobs"]
      T2["POST /work-orders/:id/status"]
      T3["POST /work-orders/:id/report"]
      T4["POST /work-orders/:id/attachments"]
      T5["POST /work-orders/:id/parts-request"]
    end
    subgraph AI
      A1["POST /ai/triage"]
      A2["POST /ai/best-technician"]
      A3["POST /ai/predict-eta"]
      A4["GET /ai/explain/:woId"]
      A5["POST /ai/reoptimize"]
    end
```

---

## 2. Customer APIs

### `POST /api/v1/requests` — create a service request
Request:
```json
{
  "customer_id": "c-1001",
  "location_id": "loc-22",
  "asset_id": "as-77",
  "channel": "app",
  "raw_text": "My internet has been down since this morning, no lights on the box."
}
```
Response `201`:
```json
{
  "request_id": "sr-5567",
  "status": "triaged",
  "work_order_id": "wo-2381",
  "ai_triage": {
    "issue_category": "network_outage",
    "issue_subtype": "fiber_no_signal",
    "priority": "p2_high",
    "required_skills": [{"code":"fiber_repair","min_level":3}],
    "predicted_parts": [{"sku":"ONT-200","qty":1}],
    "est_duration_min": 75,
    "sla_due_at": "2026-06-18T14:00:00Z",
    "confidence": 0.91
  }
}
```

### `GET /api/v1/requests/{id}/status`
Returns lifecycle status + assigned technician summary + ETA.

### `GET /api/v1/work-orders/{id}/track`
Live tracking payload (polled or via WebSocket `track:{woId}`):
```json
{
  "work_order_id": "wo-2381",
  "status": "en_route",
  "technician": {"name": "John D.", "rating": 4.8, "photo_url": "..."},
  "eta": "2026-06-18T10:45:00Z",
  "tech_location": {"lat": 12.972, "lng": 77.594},
  "distance_remaining_km": 3.1
}
```

### `POST /api/v1/work-orders/{id}/feedback`
```json
{ "rating": 5, "comment": "Fast and professional." }
```

### `POST /api/v1/work-orders/{id}/reschedule`
```json
{ "preferred_windows": ["2026-06-19T09:00:00Z/2026-06-19T12:00:00Z"] }
```
→ triggers re-optimization (FR-10.5).

---

## 3. Dispatcher APIs

### `GET /api/v1/dispatch/queue`
Open WOs needing attention, each with AI recommendation + confidence.
```json
{
  "items": [
    {
      "work_order_id": "wo-2381",
      "priority": "p2_high",
      "sla_due_at": "2026-06-18T14:00:00Z",
      "sla_risk": 0.18,
      "recommendation": {
        "technician_id": "t-104",
        "technician_name": "John D.",
        "confidence": 0.93,
        "decision_mode": "recommend"
      }
    }
  ],
  "next_cursor": null
}
```

### `GET /api/v1/work-orders/{id}/recommendation`
Full recommendation including ranked alternatives (powers the explainability drawer, FR-8.5):
```json
{
  "work_order_id": "wo-2381",
  "recommended": {
    "technician_id": "t-104",
    "technician_name": "John D.",
    "confidence": 0.93,
    "objective_breakdown": {
      "travel_min": 9, "skill_match": 0.97, "sla_slack_min": 180,
      "workload_pct": 0.55, "cost": 42.0
    },
    "explanation": "John was selected because he has 5 years of fiber-repair experience (level 5), is 3 km away (~9 min in current traffic), carries the ONT-200 part, and has a 95% first-time-fix rate on no-signal faults."
  },
  "alternatives": [
    {"technician_id":"t-119","name":"Maria L.","rank":2,"score":0.81,
     "reason_not_chosen":"12 min further; already at 90% of daily load"},
    {"technician_id":"t-131","name":"Sam K.","rank":3,"score":0.74,
     "reason_not_chosen":"skill level 3 vs required 3 (ok) but lacks ONT in van → depot detour +25 min"}
  ]
}
```

### `POST /api/v1/work-orders/{id}/assign` — accept AI rec or assign manually
```json
{ "technician_id": "t-104", "mode": "approved" }
```

### `POST /api/v1/work-orders/{id}/override` — override the AI (FR-4.8)
```json
{ "technician_id": "t-131", "reason": "Customer specifically requested Sam from last visit." }
```
Response records the override as a learning signal and re-optimizes the rest of the affected routes.

### `GET /api/v1/dispatch/sla-risks`
Ranked list of jobs trending to breach + recommended actions (FR-8.3).

### `POST /api/v1/assistant/query` — conversational console (FR-6.2)
```json
{ "query": "Which jobs are at SLA risk this afternoon and what should I do?" }
```
Response: grounded NL answer + structured references to the WOs cited.

---

## 4. Technician APIs

### `GET /api/v1/technicians/me/jobs?date=2026-06-18`
Today's optimized, sequenced job list with windows, addresses, priorities, required parts, and nav deep-links.

### `POST /api/v1/work-orders/{id}/status` — status transition (FR-9.2)
```json
{ "status": "en_route", "location": {"lat":12.95,"lng":77.61} }
```
Valid transitions enforced server-side; emits a `dispatch_event` if it impacts the schedule.

### `POST /api/v1/work-orders/{id}/report` — service report (FR-9.5)
```json
{
  "work_performed": "Replaced ONT, re-terminated fiber, verified 1Gbps sync.",
  "diagnosis": "Faulty ONT (no PON light).",
  "parts_used": [{"sku":"ONT-200","qty":1}],
  "checklist": [{"item":"Signal verified","result":"pass"}],
  "signature_data_url": "data:image/png;base64,...",
  "ai_assist": true
}
```
With `ai_assist: true`, the API can return an AI-drafted narrative from notes/photos for the tech to confirm.

### `POST /api/v1/work-orders/{id}/attachments` — multipart photo/doc upload (FR-9.4).

### `POST /api/v1/work-orders/{id}/parts-request` — request a spare part (FR-9.6)
```json
{ "part_sku": "ONT-200", "qty": 1, "urgency": "today" }
```

---

## 5. AI APIs (the intelligence plane)

These are also exposed internally as **agent tools**; some are available to dispatchers/integrators.

### `POST /api/v1/ai/triage` — understand a complaint (FR-5.1–5.3)
```json
{ "raw_text": "Hospital ICU backup power unit is failing intermittently.",
  "customer_id": "c-3001", "asset_id": "as-9100" }
```
Response: category, subtype, priority, required skills/certs, predicted parts, est duration, SLA, confidence (+ clarifying questions if confidence is low, FR-5.4).

### `POST /api/v1/ai/best-technician` — optimal assignment (FR-4.1, FR-4.2)
```json
{
  "work_order_id": "wo-2381",
  "constraints": { "respect_breaks": true, "max_detour_min": 30 },
  "weights": { "travel": 0.3, "sla": 0.4, "balance": 0.2, "cost": 0.1 }
}
```
Response: recommended technician + ranked alternatives + objective breakdown (mirrors §3 recommendation payload).

### `POST /api/v1/ai/predict-eta` — dynamic ETA (FR-7.x + Maps)
```json
{ "technician_id":"t-104", "destination":{"lat":12.97,"lng":77.59} }
```
→ `{ "eta": "2026-06-18T10:45:00Z", "travel_min": 9, "traffic": "moderate" }`

### `GET /api/v1/ai/explain/{woId}` — explainable AI (FR-6.1)
Returns the grounded NL explanation + citations for the current assignment.

### `POST /api/v1/ai/reoptimize` — trigger re-optimization (FR-4.4, FR-4.10)
```json
{ "scope": "region", "region": "south", "trigger": "traffic_incident" }
```
Response: proposed changes (auto-committed or pending approval per autonomy policy) + impact summary.

### `POST /api/v1/ai/forecast-demand` — demand forecast (FR-7.7)
```json
{ "region":"north", "skill":"hvac", "horizon_days":7 }
```

---

## 6. Admin / Config APIs (FR-12.x)

| Endpoint | Purpose |
|----------|---------|
| `GET/PUT /api/v1/config/vertical-pack` | Skill taxonomy, SLA templates, parts catalog, checklists |
| `GET/PUT /api/v1/config/optimization-weights` | Tune objective weights |
| `GET/PUT /api/v1/config/autonomy-policy` | Which WO types auto-commit vs require approval |
| `GET /api/v1/config/roles` · `PUT .../users/:id/roles` | RBAC |
| `GET /api/v1/audit?entity=...` | Audit & AI decision logs |
| `GET /api/v1/models` | Deployed model versions + drift status |

---

## 7. Real-time channels (WebSocket)

| Channel | Who | Payload |
|---------|-----|---------|
| `dispatch:board` | Dispatcher/Manager | live WO + technician state changes |
| `track:{woId}` | Customer | technician location + ETA updates |
| `tech:{techId}` | Technician app | new/changed assignments, emergencies |
| `alerts:sla` | Dispatcher | SLA-risk escalations |

---

## 8. Webhooks / events (FR-11.7)

External systems subscribe to lifecycle events:
`work_order.created`, `work_order.assigned`, `work_order.status_changed`, `work_order.completed`, `dispatch.reoptimized`, `sla.at_risk`, `sla.breached`, `feedback.received`.

Payload (CloudEvents-style):
```json
{
  "id": "evt-88231", "type": "work_order.assigned",
  "time": "2026-06-18T10:31:02Z",
  "data": { "work_order_id": "wo-2381", "technician_id": "t-104", "mode": "auto_commit" }
}
```

---

## 9. Example error response

```json
{
  "type": "https://fieldmind.ai/errors/skill-constraint",
  "title": "Assignment violates a hard constraint",
  "status": 409,
  "detail": "Technician t-131 lacks an unexpired 'medical_gas' certification required by WO-9100.",
  "instance": "/api/v1/work-orders/wo-9100/assign"
}
```

---

## 10. Rate limiting, versioning, security

- **Versioning:** URI version (`/v1`) + additive, backward-compatible changes; breaking changes → `/v2`.
- **Rate limits:** per-token; AI endpoints have separate, lower quotas (cost control, NFR-Cost1).
- **Security:** OIDC + JWT; scopes (`customer:read`, `dispatch:write`, `ai:invoke`, `admin:config`); mTLS service-to-service; input validation (Pydantic); customer free-text treated as data (prompt-injection guard, NFR-Sec5); audit on all writes.

---

*Next: [07 · Business Use Cases →](07-Use-Cases.md)*
