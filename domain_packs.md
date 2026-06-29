# FieldMind Domain Packs — one product, many industries

FieldMind's engine is industry-neutral. Everything that makes a demo read as
"telecom" vs "renewable energy" vs "facilities management" is isolated in a
**Domain Pack**. Switch the `DOMAIN` env var (and re-seed) to re-skin the entire
product — data, AI-understanding rules, SLA/criticality, impact model and UI
branding — with no engine code changes.

```
DOMAIN=telecom     → FTTH/MPLS/tower faults, "customers affected"               (original)
DOMAIN=renewable   → SCADA alarms on inverters/transformers/BESS, "kW at risk"  (Vena Group ✅ built)
DOMAIN=facilities  → HVAC/MEP/BMS/fire faults in buildings, "occupants / life-safety" (Alghanim ✅ built)
```

All three packs are built and verified. Switch with the `DOMAIN` env var (set in
`docker-compose.yml`) and re-seed.

## What is domain-neutral (built once, reused by every pack)
- The optimizer (feasibility filter + soft-objective scoring + solver)
- The 3 agents' orchestration: **Agent 1** understand, **Agent 2** dispatch,
  **Agent 3** reschedule, plus auto-reassign-on-decline
- The assignment state machine, slot-locking, SLA timer, alarm **correlation**
- The API surface, workers, dashboards, dispatcher UI and technician PWA
- The database schema (generic `customers / sites / technicians / skills / parts /
  work_orders / assignments / …`) — **no per-domain migration**

## What a Domain Pack supplies
A pack is a single `DomainPack` object ([backend/app/domains/base.py](backend/app/domains/base.py)):

| Group | Fields | Consumed by |
|---|---|---|
| Branding | `brand` (name, tagline, zone_label, impact_title, kpi_label) | `GET /api/v1/config` → the whole UI |
| World | `skills, parts, tiers, criticality, sla_matrix, zones, category_skills/parts, asset_types, raw_templates, channels, tech_categories, magnitude_fn` | [scripts/seed.py](backend/scripts/seed.py) |
| Understanding | `extract_rules`, `fallback_rule`, `impact_fn` | [services/llm.py](backend/app/services/llm.py) `_stub_extract` |
| Scenarios | `flagship`, `emergency`, `outage_cluster` | seed + demo injectors in [main.py](backend/app/main.py) |

`get_domain()` ([backend/app/domains/__init__.py](backend/app/domains/__init__.py))
returns the pack for `settings.domain` (default `telecom`).

## How the seams read the active pack
- **Synthetic world** — `seed.py` pulls all constants from `get_domain()`.
- **AI understanding** — `_stub_extract` is a generic rule-runner: first rule whose
  keywords match the alarm/work-order text wins; deterministic rules still own
  SLA (from the policy table), readiness, confidence and routing. Priority stays
  `P1..P4` internally (P1 = "Critical") so SLA lookup, scoring and the priority
  pill are unchanged across domains.
- **Impact model** — each pack's `impact_fn` emits a domain-neutral
  `impact = { headline, severity, factors[] }` block (stored in the
  `work_orders.understanding` JSONB — no schema change). The UI renders the
  factors as a label/value grid, so it works for any domain with no per-domain UI.
- **Scoring criticality** — `build_wo_dict` injects the pack's `criticality`
  weights; the optimizer reads them unchanged.

## Add a new industry
1. Create `backend/app/domains/<name>.py` exposing `PACK: DomainPack` (skills,
   parts, zones, SLA, extract rules, impact_fn, branding — see
   [renewable.py](backend/app/domains/renewable.py) / [facilities.py](backend/app/domains/facilities.py)).
2. Register it in `backend/app/domains/__init__.py`.
3. `DOMAIN=<name>`, re-seed. Done — no engine, schema, or UI code changes.

## Verify a pack
```powershell
$env:DOMAIN="renewable"
docker compose --profile app up -d --build
docker compose --profile app exec api python -m scripts.seed
# Dispatcher http://localhost:5173 · Technician http://localhost:5173/t · API http://localhost:8080/docs
```
Regression for the original product: with `DOMAIN=telecom` the full test suite
(51 unit + 5 integration) and `alembic check` stay green — the refactor is
behaviour-preserving.
