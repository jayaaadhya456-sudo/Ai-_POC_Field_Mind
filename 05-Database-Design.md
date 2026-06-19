# 05 · Database Design

**Product:** FieldMind AI · **Primary store:** PostgreSQL 15+ with **PostGIS** (geospatial) · **Cache:** Redis · **Vector:** Chroma/Pinecone · **Object store:** S3-compatible (photos, reports).

This document gives the **entity model, ER diagram, table-by-table schema, key relationships, and indexing strategy**.

---

## 1. ER Diagram (core operational model)

```mermaid
erDiagram
    CUSTOMER ||--o{ SERVICE_LOCATION : has
    CUSTOMER ||--o{ CONTRACT : holds
    CUSTOMER ||--o{ ASSET : owns
    CUSTOMER ||--o{ SERVICE_REQUEST : raises
    CONTRACT ||--o{ SLA_TERM : defines
    ASSET ||--o{ WARRANTY : covered_by
    SERVICE_REQUEST ||--|| WORK_ORDER : becomes
    WORK_ORDER ||--o{ WORK_ORDER_SKILL : requires
    WORK_ORDER ||--o{ WORK_ORDER_PART : needs
    WORK_ORDER ||--o{ WO_STATUS_HISTORY : logs
    WORK_ORDER ||--o{ AI_RECOMMENDATION : evaluated_by
    WORK_ORDER ||--o| DISPATCH_DECISION : resolved_by
    WORK_ORDER ||--o{ JOB_VISIT : split_into
    WORK_ORDER ||--o| SERVICE_REPORT : closed_with
    WORK_ORDER ||--o{ CUSTOMER_FEEDBACK : rated_by

    TECHNICIAN ||--o{ TECH_SKILL : has
    TECHNICIAN ||--o{ TECH_CERTIFICATION : holds
    TECHNICIAN ||--o{ AVAILABILITY : scheduled_by
    TECHNICIAN ||--o{ TECH_LOCATION : tracked_by
    TECHNICIAN ||--o{ VAN_INVENTORY : stocks
    TECHNICIAN ||--o{ DISPATCH_DECISION : assigned_in
    TECHNICIAN ||--o{ JOB_VISIT : performs
    TECHNICIAN ||--o| PERFORMANCE_SCORE : scored_by

    SKILL ||--o{ TECH_SKILL : referenced_by
    SKILL ||--o{ WORK_ORDER_SKILL : referenced_by
    PART ||--o{ WORK_ORDER_PART : referenced_by
    PART ||--o{ VAN_INVENTORY : stocked_as
    PART ||--o{ DEPOT_INVENTORY : stored_as

    AI_RECOMMENDATION ||--o{ AI_REC_CANDIDATE : ranks
    DISPATCH_DECISION ||--o{ DISPATCH_EVENT : produces
```

> Geospatial columns (`geography(Point,4326)`) live on `SERVICE_LOCATION`, `TECH_LOCATION`, and depot rows to power "nearest technician" queries via PostGIS.

---

## 2. Schema by domain

Notation: **PK** primary key, **FK** foreign key. POC uses `UUID` PKs and `TIMESTAMPTZ` timestamps. Enumerations shown as CHECK/`enum` types.

### 2.1 Customer domain

**`customers`**
| Column | Type | Notes |
|--------|------|-------|
| id | UUID **PK** | |
| name | text | |
| customer_type | enum(`residential`,`business`) | |
| vip_tier | enum(`standard`,`priority`,`vip`) | drives prioritization (FR-1.1) |
| primary_phone | text | |
| email | text | |
| preferred_channel | enum(`sms`,`email`,`whatsapp`,`call`,`app`) | |
| language | text | i18n |
| churn_risk | numeric(4,3) | model output (FR-1.6) |
| crm_external_id | text | CRM link |
| created_at / updated_at | timestamptz | |

**`service_locations`**
| Column | Type | Notes |
|--------|------|-------|
| id | UUID **PK** | |
| customer_id | UUID **FK** → customers | |
| label | text | "Home", "Plant B" |
| address | text | |
| geo | geography(Point,4326) | PostGIS, indexed (GIST) |
| access_notes | text | gate codes, hours |
| timezone | text | |

**`contracts`**
| Column | Type | Notes |
|--------|------|-------|
| id | UUID **PK** | |
| customer_id | UUID **FK** | |
| tier | enum(`bronze`,`silver`,`gold`,`platinum`) | |
| coverage_hours | jsonb | e.g., 24x7 vs business hours |
| start_date / end_date | date | |
| penalty_terms | jsonb | breach penalties |

**`sla_terms`**
| Column | Type | Notes |
|--------|------|-------|
| id | UUID **PK** | |
| contract_id | UUID **FK** | |
| priority | enum(`p1_critical`,`p2_high`,`p3_normal`,`p4_low`) | |
| response_minutes | int | time to first contact/assignment |
| onsite_minutes | int | time to arrival |
| restore_minutes | int | time to resolution |

**`assets`** (the thing being serviced)
| Column | Type | Notes |
|--------|------|-------|
| id | UUID **PK** | |
| customer_id | UUID **FK** | |
| location_id | UUID **FK** → service_locations | |
| asset_type | text | "fiber_ont","hvac_rooftop","solar_inverter" |
| make / model / serial | text | |
| installed_at | date | |
| iot_device_id | text | telemetry link (FR-11.5) |
| last_service_at | timestamptz | |

**`warranties`**
| Column | Type | Notes |
|--------|------|-------|
| id | UUID **PK** | |
| asset_id | UUID **FK** | |
| type | enum(`manufacturer`,`extended`,`service_plan`) | |
| covers | jsonb | parts/labor scope |
| start_date / end_date | date | |

### 2.2 Service request & work order domain

**`service_requests`** (raw intake, pre-triage)
| Column | Type | Notes |
|--------|------|-------|
| id | UUID **PK** | |
| customer_id | UUID **FK** | |
| location_id | UUID **FK** | |
| asset_id | UUID **FK** (nullable) | |
| channel | enum(`web`,`app`,`chat`,`phone`,`sms`,`iot`) | |
| raw_text | text | the customer's words (input to NLU) |
| created_at | timestamptz | |
| status | enum(`new`,`triaged`,`converted`,`rejected`) | |

**`work_orders`** (the dispatchable unit — PRD FR-2.x)
| Column | Type | Notes |
|--------|------|-------|
| id | UUID **PK** | human-friendly `wo_number` also stored |
| request_id | UUID **FK** → service_requests | |
| customer_id | UUID **FK** | |
| location_id | UUID **FK** | |
| asset_id | UUID **FK** (nullable) | |
| issue_category | text | AI-classified |
| issue_subtype | text | |
| description | text | normalized issue |
| priority | enum(`p1_critical`...`p4_low`) | AI-derived (FR-2.2) |
| sla_due_at | timestamptz | computed from sla_terms |
| est_duration_min | int | ML output |
| classification_confidence | numeric(4,3) | |
| status | enum (see lifecycle) | FR-2.3 |
| assigned_tech_id | UUID **FK** → technicians (nullable) | |
| scheduled_start / scheduled_end | timestamptz | |
| created_at / updated_at | timestamptz | |

Status enum: `new, triaged, assigned, accepted, en_route, on_site, in_progress, paused, completed, closed, cancelled, rescheduled, escalated`.

**`work_order_skills`** (required skills, M:N to skills)
| Column | Type | Notes |
| id | UUID **PK** | |
| work_order_id | UUID **FK** | |
| skill_id | UUID **FK** → skills | |
| min_level | int (1–5) | |
| mandatory | bool | hard vs preferred |

**`work_order_parts`** (predicted/required parts)
| Column | Type | Notes |
| id | UUID **PK** | |
| work_order_id | UUID **FK** | |
| part_id | UUID **FK** → parts | |
| qty | int | |
| source | enum(`predicted`,`confirmed`) | |

**`wo_status_history`** (audit — FR-2.8)
| id PK · work_order_id FK · from_status · to_status · actor_type(`ai`,`dispatcher`,`technician`,`customer`,`system`) · actor_id · reason · at timestamptz |

**`job_visits`** (multi-day/multi-visit — FR-2.5)
| id PK · work_order_id FK · visit_no · technician_id FK · scheduled_start/end · status · notes |

**`service_reports`** (completion — FR-2.6, FR-9.5)
| id PK · work_order_id FK · technician_id FK · work_performed text · diagnosis text · time_on_site_min · signature_url · ai_drafted bool · submitted_at |

**`wo_attachments`** (photos/docs in object store)
| id PK · work_order_id FK · kind(`photo`,`doc`,`signature`) · url · uploaded_by · at |

**`wo_checklist_results`**
| id PK · work_order_id FK · checklist_item · result(`pass`,`fail`,`na`) · note |

### 2.3 Technician domain

**`technicians`** (PRD FR-3.x)
| Column | Type | Notes |
|--------|------|-------|
| id | UUID **PK** | |
| name | text | |
| phone / email | text | |
| home_base_geo | geography(Point,4326) | |
| employment_type | enum(`employee`,`contractor`) | |
| zone | text | jurisdiction (hard constraint) |
| active | bool | |

**`skills`** (catalog) — `id PK · code · name · category`
**`parts`** (catalog) — `id PK · sku · name · category · cost · weight`

**`tech_skills`** — `id PK · technician_id FK · skill_id FK · level(1–5) · years`
**`tech_certifications`** — `id PK · technician_id FK · cert_code · name · issued_at · expires_at` (expiry enforced as constraint)
**`availability`** — `id PK · technician_id FK · date · shift_start · shift_end · breaks jsonb · status(on_shift/off/time_off)`
**`tech_locations`** (live GPS, high-write → also cached in Redis) — `technician_id FK · geo geography(Point,4326) · heading · speed · recorded_at`
**`van_inventory`** — `id PK · technician_id FK · part_id FK · qty`
**`depot_inventory`** — `id PK · depot_id · geo · part_id FK · qty`
**`performance_scores`** — `technician_id FK · score(0–100) · ftfr · on_time_pct · csat · rework_rate · productivity · computed_at`

### 2.4 AI & dispatch domain (the differentiator)

**`ai_recommendations`** (FR-4.7 — what the AI proposed)
| Column | Type | Notes |
|--------|------|-------|
| id | UUID **PK** | |
| work_order_id | UUID **FK** | |
| recommended_tech_id | UUID **FK** | |
| confidence | numeric(4,3) | |
| objective_breakdown | jsonb | travel/SLA/balance/cost contributions |
| explanation_text | text | NL "why" (RAG output) |
| model_versions | jsonb | agent + ML + optimizer versions (NFR-X2) |
| created_at | timestamptz | |

**`ai_rec_candidates`** (the ranked alternatives — "why not X?")
| id PK · recommendation_id FK · technician_id FK · rank · score · reason_not_chosen text · travel_min · skill_match · load_pct |

**`dispatch_decisions`** (FR-4.8 — what actually happened)
| Column | Type | Notes |
|--------|------|-------|
| id | UUID **PK** | |
| work_order_id | UUID **FK** | |
| recommendation_id | UUID **FK** (nullable) | links to AI rec |
| final_tech_id | UUID **FK** | |
| decision_mode | enum(`auto_commit`,`approved`,`overridden`,`manual`) | |
| overridden | bool | |
| override_reason | text | learning signal (§ AI doc) |
| decided_by | enum(`ai`,`dispatcher`) | |
| decided_at | timestamptz | |

**`dispatch_events`** (re-optimization / disruptions — FR-4.4)
| id PK · work_order_id FK (nullable) · event_type(`traffic_delay`,`no_show`,`sick_leave`,`emergency`,`reschedule`,`parts_shortage`,`reoptimize`) · payload jsonb · impact jsonb · at |

**`customer_feedback`** (FR-10.6)
| id PK · work_order_id FK · customer_id FK · rating(1–5) · comment text · sentiment numeric · at |

**`predictions_log`** (every ML prediction, for drift & traceability)
| id PK · model_name · model_version · work_order_id FK · input_features jsonb · output jsonb · created_at |

**`audit_log`** (NFR-Sec4) — `id PK · actor · action · entity_type · entity_id · before jsonb · after jsonb · at`

---

## 3. Key relationships & integrity rules

- A **service_request** converts to exactly one **work_order** (1:1); a work order may split into multiple **job_visits** (1:N) for multi-day work.
- A **work_order** has many required **skills** and **parts** (M:N via junction tables).
- Each **work_order** can have many **ai_recommendations** over its life (re-optimization), but the *current* recommendation links to one **dispatch_decision**.
- **Hard-constraint integrity** (skill level, cert expiry, zone) is enforced both in the optimizer and via DB constraints/validation where possible so the system *cannot* persist an illegal assignment.
- **Soft delete** + `audit_log` for all mutable business entities (compliance, NFR-C1).
- **Geospatial:** `service_locations.geo`, `tech_locations.geo`, depot geo use PostGIS `GIST` indexes for `ST_DWithin` / `ST_Distance` nearest-tech queries.

---

## 4. Indexing & performance strategy

| Concern | Index / technique |
|---------|-------------------|
| Nearest available technician | `GIST(geo)` on tech_locations + composite filter on skills/availability |
| Open WOs by SLA risk | B-tree on `(status, sla_due_at)`; partial index `WHERE status IN ('triaged','assigned')` |
| Live dashboard queries | Materialized views for KPIs; Redis cache for tech live state |
| High-write GPS | Write to Redis (hot) + periodic flush to `tech_locations` (warm) |
| WO lookups | B-tree on `(customer_id)`, `(assigned_tech_id, scheduled_start)` |
| Audit/history | Append-only, partitioned by month (`wo_status_history`, `predictions_log`, `audit_log`) |
| Analytics | Read replica / OLAP warehouse; nightly + streaming aggregation |

---

## 5. Vector store (RAG corpus)

Stored in Chroma/Pinecone, **not** in PostgreSQL:

| Collection | Document | Metadata |
|------------|----------|----------|
| `tech_profiles` | technician experience narrative | tech_id, skills, zone |
| `asset_kb` | manuals, troubleshooting guides | asset_type, make/model |
| `resolved_cases` | past resolved WO summaries | category, asset, outcome |
| `policies_sla` | contract/SLA/policy docs | tier, vertical |

Each chunk carries an embedding + source pointer so explanations can **cite** the source. A sync job re-embeds updated profiles/cases.

---

## 6. Seed data plan (for the POC demo)

To make the demo realistic (see [11-Demo-Flow-and-Customer-Journey.md](11-Demo-Flow-and-Customer-Journey.md)):
- **3 verticals** (telecom, HVAC, utilities) with appropriate skill taxonomies & parts catalogs.
- ~**60–150 technicians** across a metro area with varied skills, certs, locations, and performance scores.
- ~**500–2,000 historical work orders** with outcomes (to train POC models and populate RAG).
- A live queue of **open work orders** plus scripted **disruption events** for the demo (traffic, emergency, sick leave).
- Real lat/long points across a city so Maps distance/traffic calls return believable ETAs.

---

## 7. Example DDL (illustrative)

```sql
CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TYPE wo_status AS ENUM
  ('new','triaged','assigned','accepted','en_route','on_site',
   'in_progress','paused','completed','closed','cancelled',
   'rescheduled','escalated');

CREATE TABLE work_orders (
  id                 uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  wo_number          text UNIQUE NOT NULL,
  request_id         uuid REFERENCES service_requests(id),
  customer_id        uuid NOT NULL REFERENCES customers(id),
  location_id        uuid NOT NULL REFERENCES service_locations(id),
  asset_id           uuid REFERENCES assets(id),
  issue_category     text,
  issue_subtype      text,
  description        text,
  priority           text CHECK (priority IN ('p1_critical','p2_high','p3_normal','p4_low')),
  sla_due_at         timestamptz,
  est_duration_min   int,
  classification_confidence numeric(4,3),
  status             wo_status NOT NULL DEFAULT 'new',
  assigned_tech_id   uuid REFERENCES technicians(id),
  scheduled_start    timestamptz,
  scheduled_end      timestamptz,
  created_at         timestamptz NOT NULL DEFAULT now(),
  updated_at         timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX idx_wo_sla_open ON work_orders (status, sla_due_at)
  WHERE status IN ('new','triaged','assigned');

CREATE TABLE tech_locations (
  technician_id uuid NOT NULL REFERENCES technicians(id),
  geo           geography(Point,4326) NOT NULL,
  heading       numeric,
  speed         numeric,
  recorded_at   timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX idx_techloc_geo ON tech_locations USING GIST (geo);

-- Nearest available, skilled technicians (illustrative)
-- SELECT t.id, ST_Distance(tl.geo, :job_geo) AS dist_m
-- FROM technicians t
-- JOIN LATERAL (SELECT geo FROM tech_locations
--               WHERE technician_id=t.id ORDER BY recorded_at DESC LIMIT 1) tl ON true
-- JOIN tech_skills ts ON ts.technician_id=t.id
-- WHERE ts.skill_id=:skill AND ts.level>=:min_level AND t.active
--   AND ST_DWithin(tl.geo, :job_geo, 30000)
-- ORDER BY dist_m LIMIT 10;
```

---

*Next: [06 · API Design →](06-API-Design.md)*
