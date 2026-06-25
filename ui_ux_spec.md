# UI/UX Specification — FieldMind AI

Two apps: the **dispatcher dashboard** (desktop) and the **technician PWA** (mobile). Every screen binds to the contracts in `04`; the typed API client is generated from those contracts so the UI cannot drift from the backend.

---

## 1. Dispatcher app shell
A left sidebar (FieldMind brand; nav: Queue, Dispatch, Schedule, Metrics, Incidents; user/role at the bottom) plus a main content pane. Role-gated: dispatcher and admin see all; technician is redirected to the PWA.

---

## 2. Work Order Queue (landing)
Binds to `GET /work-orders`. A toolbar (search, zone filter, status filter, open count) over a list of rows. Each row: WO id + age · customer/site + issue (or "awaiting understanding…") · priority pill (P1 red, P2 amber, P3 neutral) · status/routing badge (`auto` info, `review` warning, `dispatched` success, `received` neutral, `triage` danger) with confidence % · SLA timer (red when tight) · chevron. Clicking a `review`/`understood` row opens the Agent 1 console.

---

## 3. Agent 1 — Understanding console
Binds to `POST /work-orders/{id}/understand` (contract 7.1). Two panes:
- **Left — incoming work order (raw):** customer/site, the verbatim multi-language complaint, CRM context silently pulled in (equipment on account, 30-day fault history, channel).
- **Right — AI understanding:** every field with a confidence chip (green ≥90%, amber 70–89%, red <70%): issue type, ranked root-cause candidates, priority with drivers, SLA (rule-derived, marked), estimated duration, required skills, recommended parts, **network-impact** (customers affected, enterprise, backhaul, revenue risk), **dispatch-readiness** with blockers, repeat-failure probability, flags. Header shows overall confidence and the routing badge. Actions: Confirm & dispatch (→ Agent 2), Override (captures correction).

The green/amber/red coding tells the dispatcher exactly where to look; the routing badge is the visible output of the confidence layer.

---

## 4. Agent 2 — Dispatch console
Binds to `POST /work-orders/{id}/dispatch` (contract 7.2). Header: WO id, issue, priority, SLA clock. Left: compact WO summary (skills, parts, duration, zone) plus the feasibility line ("4 of 11 eligible"). Right: ranked technician recommendations — the top card emphasized (2px info border), each showing rank, name, dispatch score, ETA, expected SLA, sub-score chips (travel, sla, criticality, tech-FTF, load, proficiency), and the grounded reason; Confirm / Override on the top card; runners-up as compact rows. Confirm calls `POST /assignments` and shows the slot lock; a `409` prompts re-dispatch.

---

## 5. Agent 3 — Schedule board + reschedule
Binds to `GET /schedule`, `POST /reschedule`, `POST /reschedule/{run_id}/apply`. A disruption banner (when an event fires) over a technician-row timeline board (08:00–17:00 axis; job blocks; the injected emergency highlighted). Below: the reschedule options panel — 2–3 cards (Minimize SLA risk [recommended], Minimize travel, Balanced), each with jobs changed, travel saved, SLA improvement, confidence, and reason; Apply per card. Applying re-optimizes the board and re-notifies technicians.

---

## 6. Metrics dashboard
Binds to `GET /dashboard/metrics`. Before/after KPI cards (SLA compliance, utilization, FTF, dispatch time, travel index, manual effort) and the executive truck-roll cost-saved tile. Below: a recent-decisions audit list (agent badge · summary · operator action) linking to the full `decision_audit`.

---

## 7. Incidents (mass-outage) view
Binds to `GET /incidents`. Lists correlated parent incidents (zone, alarm cluster, linked ticket count, "major incident" flag). Selecting one shows the grouped tickets under one `parent_incident_id` — the "dispatch once, not 50 times" story.

---

## 8. Technician PWA (mobile)
A phone-framed app. Header (brand, notifications). Assigned-job card: New job + priority pills; issue + site; location/ETA, time window/SLA, required skills, parts to load (with "✓ on your van"); Accept / Decline. A status stepper (Notified → Accept → En route → On site → Done) reflects the assignment state machine; transitions call `PATCH /assignments/{id}/status`, and Decline publishes a disruption event back to Agent 3. The app reports GPS on a timer to feed the disruption detector.

---

## 9. Design notes
- Status/priority/confidence use consistent semantic colors across every screen.
- Wireframes are structural; visual polish (branding, density, responsive breakpoints) is a later pass.
- The schedule board ships in its simplest useful form for the POC; drag-to-reassign and zoom are roadmap (`10`).
