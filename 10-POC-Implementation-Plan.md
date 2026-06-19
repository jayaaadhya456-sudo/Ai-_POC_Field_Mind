# 10 · POC Implementation Plan

**Product:** FieldMind AI · **Goal:** a working, demoable POC that exercises the full loop (understand → predict → optimize → explain → adapt) on realistic seeded data, across 3 verticals, in ~6–8 weeks with a small team.

---

## 1. Technology Stack (final, for the POC)

| Layer | Choice | Why |
|-------|--------|-----|
| **Web frontend** | React.js + Tailwind CSS + Vite; Google Maps JS / Mapbox GL; `socket.io`/native WS; Recharts | Fast to build, great map + dashboard UX |
| **Mobile** | **PWA** (React) for POC (installable, camera, geolocation) → React Native for GA | One codebase for the demo; avoids app-store friction |
| **Backend** | **Python FastAPI**, Pydantic v2, Uvicorn/Gunicorn | Async, typed, OpenAPI out-of-the-box; same language as AI/ML |
| **AI agent** | **LangChain** + Claude (latest) via API; structured tool-calling | Agent orchestration + tool-use; model-agnostic abstraction |
| **LLM** | Claude (Opus-class for agent/explain, Haiku-class for cheap classify) | Strong agentic reasoning; cost routing |
| **ML** | **scikit-learn**, **XGBoost**, pandas, joblib | Tabular models; fast; no GPU needed |
| **Optimization** | **Google OR-Tools** (CP-SAT + Routing) | Assignment + VRPTW |
| **Vector DB / RAG** | **Chroma** (embedded for POC) | Zero-infra RAG; swap to Pinecone later |
| **Database** | **PostgreSQL 15 + PostGIS** | Relational + geospatial |
| **Cache / live state / queue** | **Redis** (+ Redis Streams as the event bus) | GPS hot-state, pub/sub, lightweight events |
| **Object store** | MinIO (S3-compatible) | Photos, reports, signatures |
| **Maps/Traffic** | **Google Maps Platform** (Distance Matrix, Directions, Geocoding) | Live ETAs |
| **Weather** | OpenWeather (or similar) | Duration/risk signals |
| **Auth** | OAuth2/OIDC (Keycloak or Auth0 dev tier) + JWT | RBAC per persona |
| **Containerization** | **Docker** + **Docker Compose** (local), one cloud VM/K8s for hosted demo | Reproducible; one-command spin-up |
| **CI/CD** | GitHub Actions (lint, test, build, deploy) | Standard |
| **Observability** | Structured logs + a simple metrics page; AI decision log table | Enough for POC; full stack later |

---

## 2. Repository Layout (monorepo)

```
fieldmind-ai/
├─ docker-compose.yml            # one-command local stack
├─ .env.example                  # API keys (Maps, LLM), DB creds
├─ README.md
├─ infra/                        # IaC, k8s manifests (hosted demo)
├─ db/
│  ├─ migrations/                # Alembic
│  └─ seed/                      # seed scripts + synthetic data generators
├─ services/
│  ├─ gateway/                   # FastAPI API gateway + WS fan-out + auth
│  ├─ customer/                  # customer, contracts, SLA, warranty
│  ├─ workorder/                 # WO lifecycle, history, attachments
│  ├─ technician/                # profiles, skills, availability, location
│  ├─ inventory/                 # parts, van/depot stock
│  ├─ dispatch/                  # orchestrator + autonomy policy
│  ├─ schedule/                  # routing/sequencing + maps client
│  ├─ notification/              # multi-channel (simulated SMS/email)
│  ├─ analytics/                 # KPI aggregation
│  └─ feedback/                  # ratings + sentiment
├─ ai/
│  ├─ agent/                     # LangChain agent + tool definitions
│  ├─ ml/                        # training + serving (duration, SLA, skill, demand…)
│  ├─ optimizer/                 # OR-Tools models (assignment + VRPTW)
│  └─ rag/                       # embeddings, Chroma, explainability prompts
├─ web/                          # React dashboard (dispatcher/manager/admin)
├─ customer-app/                 # React customer portal + tracking
├─ mobile-pwa/                   # React technician PWA
└─ tests/                        # unit + integration + demo smoke tests
```

> For a fast POC these can also run as **modules within a single FastAPI app** (a "modular monolith") and be split into separate containers only where it helps the demo (optimizer, agent). This reduces ops overhead while preserving the microservice boundaries from [03-System-Architecture.md](03-System-Architecture.md).

---

## 3. Build Plan — 4 Sprints (2 weeks each ≈ 8 weeks)

### Sprint 0 (pre-work, ~3 days)
- Repo scaffold, Docker Compose (Postgres+PostGIS, Redis, MinIO, Chroma), CI.
- `.env` with Google Maps + LLM keys.
- DB schema + Alembic migrations from [05-Database-Design.md](05-Database-Design.md).
- **Synthetic data generator** (the single most important enabler of a good demo).

### Sprint 1 — Foundations & Data (Weeks 1–2)
**Goal:** the data + core CRUD + maps work end-to-end.
- Customer, Work Order, Technician, Inventory services (CRUD + lifecycle).
- Seed 3 verticals: skills taxonomy, parts catalog, SLA templates; ~100 techs; ~1,500 historical WOs; live open queue; realistic city geo points.
- Google Maps client: geocoding + distance matrix + directions, with caching.
- Auth + RBAC; basic web shell + login.
**Demo checkpoint:** create a WO, see techs on a map, get real travel times.

### Sprint 2 — Intelligence Core (Weeks 3–4)
**Goal:** the AI actually decides.
- **ML models** trained on seed data: duration, SLA-breach, skill, parts, performance score (+ heuristic fallbacks).
- **OR-Tools optimizer**: assignment + route sequencing with hard constraints + weighted objective; single-job (fast) and batch (region) modes.
- **AI Agent** (LangChain): NLU/classify + tool-calling (`classify`, `predict`, `search_technicians`, `check_parts`, `travel_matrix`, `optimize`, `commit`); structured output; confidence gate.
- Dispatch Orchestrator + autonomy policy.
**Demo checkpoint:** free-text complaint → auto-assigned optimal tech in <5 s.

### Sprint 3 — Explainability, Experience & Adaptation (Weeks 5–6)
**Goal:** trust + the human/customer/tech surfaces + live re-optimization.
- **RAG + explainability**: embed tech profiles/cases/SLAs into Chroma; "Why X?" endpoint + dispatcher console.
- **Dispatcher dashboard**: live board (map+list), assignment queue, explainability drawer, SLA-risk panel, override.
- **Technician PWA**: job list, nav deep-link, status, photo upload, signature, checklist, parts request, AI-drafted report.
- **Customer portal**: request, live tracking + ETA, reschedule, feedback.
- **Re-optimization**: disruption events (traffic/sick/emergency/reschedule) + impact detector + re-solve + notify.
**Demo checkpoint:** the full live demo story (see [11-Demo-Flow](11-Demo-Flow-and-Customer-Journey.md)) runs end-to-end, including an injected disruption.

### Sprint 4 — Analytics, Polish & Demo Hardening (Weeks 7–8)
**Goal:** prove value + make it demo-bulletproof.
- **Analytics dashboard**: utilization, FTFR, travel, SLA, CSAT, cost — with **before/after (baseline vs AI)** toggle.
- Demand forecast + manager EOD summary (assistant).
- Notification simulation (SMS/email panels), WebSocket live updates polish.
- **Demo mode**: scripted scenarios + "reset to clean state" button; seeded disruptions on cue.
- Load/latency tuning (parallel tool calls, distance-matrix caching, optimizer time-boxing); error handling + AI fallback path.
- Demo script rehearsal + recorded fallback video.

---

## 4. The "Before vs After" baseline (critical for ROI demo)

To show value, the POC computes two numbers for the same workload:
- **Baseline (simulated manual dispatch):** greedy/FIFO + nearest-available assignment ignoring global optimization (mimics a human dispatcher).
- **FieldMind (AI-optimized):** the full optimizer + agent.

Both run on the **same seeded job set**, and the analytics dashboard shows the delta (travel, FTFR proxy via skill/parts match, SLA compliance, utilization). This is the money slide in the demo, grounded in the platform's own computation rather than just claims.

---

## 5. Synthetic Data Strategy

Realism sells. The generator produces:
- **Geography:** real lat/long clusters across a chosen metro (e.g., a city), so Maps returns believable ETAs.
- **Technicians:** varied skills (per vertical), certs (some expiring), home bases, shifts, performance scores, van stock.
- **History:** ~1,500 resolved WOs with outcomes (duration actuals, FTFR, parts used, ratings) → trains ML + populates RAG.
- **Live queue:** a believable morning of open work with mixed priorities.
- **Scripted disruptions:** a traffic incident, a sick-leave, an emergency, a reschedule — fired on demand for the demo.

---

## 6. Team & Roles (lean POC team)

| Role | Count | Focus |
|------|-------|-------|
| Full-stack / Backend (FastAPI) | 2 | Services, APIs, integration |
| AI/ML Engineer | 1–2 | Agent, ML models, optimizer, RAG |
| Frontend (React) | 1 | Dashboard + customer + PWA |
| Solution Architect / PM (you) | 1 | Design, demo narrative, GTM, customer fit |
| (Optional) Designer | 0.5 | UX polish for demo |

**4–6 people, 6–8 weeks** is a realistic envelope for a high-quality POC.

---

## 7. Local quick-start (developer experience)

```bash
# 1. clone + configure
cp .env.example .env          # add GOOGLE_MAPS_API_KEY, ANTHROPIC_API_KEY

# 2. bring up infra + services
docker compose up -d          # postgres+postgis, redis, minio, chroma, services

# 3. migrate + seed
make migrate
make seed VERTICAL=telecom    # or hvac / utilities

# 4. train POC models
make train                    # duration, sla, skill, performance models

# 5. open
#   http://localhost:5173      -> dispatcher dashboard
#   http://localhost:5174      -> customer portal
#   http://localhost:5175      -> technician PWA
#   http://localhost:8000/docs -> API (OpenAPI)
```

---

## 8. Cost control (LLM + Maps) in the POC

| Lever | Approach |
|-------|----------|
| LLM tokens | Route classification to a small/fast model; cache frequent explanations; structured outputs; async non-blocking explanations |
| Maps calls | Batch distance-matrix; cache by (origin-cell, dest-cell, time-bucket); pre-warm the demo region |
| Optimizer | Time-box solves; incremental single-job inserts; region partitioning |
| Demo | "Demo mode" uses cached AI responses for the scripted path so a live demo never stalls on a slow API |

---

## 9. Risks & mitigations (POC-specific)

| Risk | Mitigation |
|------|------------|
| Live API latency during demo | Demo mode with cached happy-path responses + recorded fallback video |
| Sparse data → weak ML | Heuristic fallbacks + synthetic data tuned to look realistic |
| Optimizer too slow on big batches | Partition by region; time-box; single-job incremental mode for live ones |
| Scope creep | Lock to the P0 story map slice from [08-Personas-and-User-Stories.md](08-Personas-and-User-Stories.md) |
| LLM nondeterminism in demo | Pin model + temperature low for the agent; validate structured output; fallback path |

---

## 10. Definition of Done (POC)

The POC is "done" when, from a clean seeded state, a presenter can:
1. Submit a free-text complaint and watch it get classified + enriched.
2. See it auto-assigned to the optimal tech in seconds, with an explanation + alternatives.
3. Override an assignment and watch the schedule re-optimize.
4. Inject a disruption and watch the system re-route + notify automatically.
5. Follow the tech's mobile flow through to a completed, AI-drafted report.
6. Show the analytics dashboard with a credible before/after improvement.
…all without a manual code change, and with a one-click reset between runs.

---

*Next: [11 · Demo Flow & Customer Journey →](11-Demo-Flow-and-Customer-Journey.md)*
