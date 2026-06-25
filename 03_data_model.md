# Data Model — FieldMind AI

All timestamps are `TIMESTAMPTZ` in **UTC**. IDs are UUIDs unless noted.

---

## 1. Entity overview

```
customers ──< sites ──< work_orders ──< assignments >── technicians
                                          │                  │
                                       outcomes        technician_skills >── skills
work_orders ── (understanding JSONB)                   van_inventory >── parts_catalog
disruption_events ──> reschedule_runs                  sla_policies · criticality_weights
network_alarms (synthetic, for correlation demo)       decision_audit
```

---

## 2. PostgreSQL schema (DDL)

```sql
-- Reference / taxonomy ------------------------------------------------------
CREATE TABLE skills (
  id        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  code      TEXT UNIQUE NOT NULL,
  name      TEXT NOT NULL,
  category  TEXT NOT NULL          -- fiber | enterprise | tower | core | power | general
);

CREATE TABLE parts_catalog (
  id        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  code      TEXT UNIQUE NOT NULL,  -- e.g. 'ONT-XG-440'
  name      TEXT NOT NULL,
  category  TEXT
);

CREATE TABLE sla_policies (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  customer_tier TEXT NOT NULL,     -- healthcare|emergency|banking|government|enterprise|premium|standard
  priority      TEXT NOT NULL,     -- P1|P2|P3|P4
  response_mins INT  NOT NULL,
  restore_mins  INT  NOT NULL,
  UNIQUE (customer_tier, priority)
);

CREATE TABLE criticality_weights (   -- network criticality used by Agent 2/3 scoring
  customer_tier TEXT PRIMARY KEY,    -- healthcare ... standard
  weight        NUMERIC(3,2) NOT NULL -- healthcare=1.00 ... residential=0.40
);

-- Customers & sites ---------------------------------------------------------
CREATE TABLE customers (
  id        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name      TEXT NOT NULL,
  tier      TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE sites (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  customer_id UUID NOT NULL REFERENCES customers(id),
  address     TEXT NOT NULL,
  zone        TEXT NOT NULL,
  lat         DOUBLE PRECISION NOT NULL,
  lng         DOUBLE PRECISION NOT NULL,
  equipment   JSONB NOT NULL DEFAULT '[]',  -- [{"type":"ONT","model":"XG-440"}]
  downstream_customers INT NOT NULL DEFAULT 1,  -- for network-impact estimate
  is_backhaul BOOLEAN NOT NULL DEFAULT FALSE
);

-- Technicians ---------------------------------------------------------------
CREATE TABLE technicians (
  id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name         TEXT NOT NULL,
  zone         TEXT NOT NULL,
  home_lat     DOUBLE PRECISION NOT NULL,
  home_lng     DOUBLE PRECISION NOT NULL,
  shift_start  TIME NOT NULL,         -- depot-local; convert with depot tz
  shift_end    TIME NOT NULL,
  active       BOOLEAN NOT NULL DEFAULT TRUE,
  ftf_rate     NUMERIC(4,3) NOT NULL DEFAULT 0.800,   -- general fallback FTF
  tech_ftf     JSONB NOT NULL DEFAULT '{}',           -- {"fiber":0.95,"mpls":0.70} per category
  avg_rating   NUMERIC(3,2) NOT NULL DEFAULT 4.00,
  sla_hit_rate NUMERIC(4,3) NOT NULL DEFAULT 0.850,
  cur_lat      DOUBLE PRECISION,
  cur_lng      DOUBLE PRECISION,
  cur_pos_at   TIMESTAMPTZ
);

CREATE TABLE technician_skills (
  technician_id UUID NOT NULL REFERENCES technicians(id),
  skill_id      UUID NOT NULL REFERENCES skills(id),
  certified     BOOLEAN NOT NULL DEFAULT TRUE,
  proficiency   INT NOT NULL DEFAULT 3 CHECK (proficiency BETWEEN 1 AND 5),
  cert_expiry   DATE,                  -- optional (skills-freshness, roadmap-light)
  last_performed DATE,                 -- optional
  PRIMARY KEY (technician_id, skill_id)
);

CREATE TABLE van_inventory (
  technician_id UUID NOT NULL REFERENCES technicians(id),
  part_id       UUID NOT NULL REFERENCES parts_catalog(id),
  qty           INT NOT NULL DEFAULT 0,
  PRIMARY KEY (technician_id, part_id)
);

-- Work orders ---------------------------------------------------------------
CREATE TABLE work_orders (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  site_id       UUID NOT NULL REFERENCES sites(id),
  source_channel TEXT NOT NULL,        -- web|ivr|email|chatbot|noc
  raw_text      TEXT NOT NULL,
  language      TEXT,
  status        TEXT NOT NULL DEFAULT 'received',
                -- received|understood|dispatched|assigned|completed|triage
  understanding JSONB,                  -- Agent 1 output (contract in 04 §7.1)
  overall_confidence NUMERIC(4,3),
  routing_decision   TEXT,              -- auto_proceed|dispatcher_review|human_triage
  parent_incident_id UUID,              -- set by alarm-correlation (mass outage)
  idempotency_key    TEXT UNIQUE,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  understood_at TIMESTAMPTZ
);
CREATE INDEX idx_wo_status ON work_orders(status);
CREATE INDEX idx_wo_parent ON work_orders(parent_incident_id);

-- Network alarms (synthetic for the correlation demo) -----------------------
CREATE TABLE network_alarms (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  alarm_type  TEXT NOT NULL,           -- OLT_DOWN|FIBER_BREAK|POWER_FAIL|LOS|TOWER_RF
  zone        TEXT NOT NULL,
  site_id     UUID REFERENCES sites(id),
  raised_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
  cleared     BOOLEAN NOT NULL DEFAULT FALSE
);

-- Assignments (state machine) ----------------------------------------------
CREATE TABLE assignments (
  id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  work_order_id  UUID NOT NULL REFERENCES work_orders(id),
  technician_id  UUID NOT NULL REFERENCES technicians(id),
  state          TEXT NOT NULL DEFAULT 'proposed',
                 -- proposed|notified|accepted|en_route|on_site|completed|declined|cancelled
  scheduled_start TIMESTAMPTZ,
  scheduled_end   TIMESTAMPTZ,
  eta_mins        INT,
  dispatch_score  NUMERIC(5,4),
  confidence      NUMERIC(4,3),
  reason          TEXT,                 -- Claude explanation
  is_override     BOOLEAN NOT NULL DEFAULT FALSE,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_assign_tech_state ON assignments(technician_id, state);
CREATE UNIQUE INDEX uq_active_slot ON assignments(technician_id, scheduled_start)
  WHERE state IN ('proposed','notified','accepted','en_route','on_site');

-- Disruptions & reschedules -------------------------------------------------
CREATE TABLE disruption_events (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  type          TEXT NOT NULL,         -- emergency|delay|absence|overrun|cancel|declined|traffic
  technician_id UUID REFERENCES technicians(id),
  work_order_id UUID REFERENCES work_orders(id),
  impact_level  TEXT NOT NULL,         -- low|medium|high
  payload       JSONB,
  detected_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
  resolved      BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE reschedule_runs (
  id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  event_id       UUID REFERENCES disruption_events(id),
  options        JSONB NOT NULL,       -- ranked Pareto options (04 §7.3)
  applied_option INT,
  created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
  applied_at     TIMESTAMPTZ
);

-- Outcomes (learning loop) --------------------------------------------------
CREATE TABLE outcomes (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  assignment_id   UUID NOT NULL REFERENCES assignments(id),
  first_time_fix  BOOLEAN,
  actual_duration_mins INT,
  estimated_duration_mins INT,
  sla_met         BOOLEAN,
  customer_rating NUMERIC(3,2),
  recorded_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Audit (compliance) --------------------------------------------------------
CREATE TABLE decision_audit (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  agent         TEXT NOT NULL,         -- understanding|dispatch|reschedule
  work_order_id UUID,
  actor         TEXT,                  -- system|<user_id>
  inputs        JSONB,
  scores        JSONB,
  chosen        JSONB,
  action        TEXT,                  -- auto|confirmed|overridden|applied
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

---

## 3. Telecom skill taxonomy (seed `skills`)

| code | category |
|------|----------|
| FTTH_CERTIFIED, GPON, OTDR, FIBER_SPLICING | fiber |
| MPLS, SDWAN, BGP, ENTERPRISE_ROUTING, SWITCHING | enterprise |
| MICROWAVE, TOWER_RF, LTE_4G, NR_5G | tower |
| DWDM, CORE_TRANSPORT, NOC_OPS | core |
| POWER_SYSTEMS, BATTERY_DC | power |
| INSTALL_RESIDENTIAL, CPE_CONFIG | general |

A fiber job requires `FTTH_CERTIFIED` (+ often `OTDR`); the optimizer's performance sub-score uses `tech_ftf["fiber"]` for that job, falling back to `ftf_rate`.

---

## 4. Assignment state machine

```
proposed ─notify→ notified ─accept→ accepted ─depart→ en_route ─arrive→ on_site ─complete→ completed → outcome
   │                  │                                                                          
   └─cancel→ cancelled└─decline / no_ack→ declined ──(publishes disruption event → Agent 3 reassign)
```
Transitions enforced in `assignment_service.transition()`; illegal transitions raise. `declined`/`no_ack` publish a disruption event.

---

## 5. Vector store (ChromaDB)
- **`historical_tickets`** — resolved WO text embeddings; metadata: issue_type, actual_duration, parts_used, skills_used. Grounds Agent 1's type/duration/parts estimates.
- **`skills_catalog`** — skill descriptions/synonyms; maps fuzzy free-text to canonical `skills.code`.

Embeddings: `all-MiniLM-L6-v2` locally for POC. Top-k similarity feeds Agent 1 confidence.

---

## 6. Redis keys
| Key | Type | Purpose | TTL |
|-----|------|---------|-----|
| `schedule:tech:{id}` | sorted set | live ordered slots | none |
| `maps:dm:{from}:{to}` | string | cached ETA | 1h |
| `lock:tech:{id}` | string | assignment lock | 30s |
| `gps:tech:{id}` | string | last GPS ping | 5m |
| `events:disruption` | pub/sub | disruption bus | — |

---

## 7. Seed data (POC)
~50 technicians across 5 zones with telecom skill/cert/proficiency and `tech_ftf` spreads and van inventories; ~30 customers across all tiers; SLA + criticality matrices; ~25 parts; ~5,000 synthetic work orders across telecom fault types and languages; a set of synthetic `network_alarms` (some co-located/co-timed for the mass-outage correlation demo). Generation script in `09`.
