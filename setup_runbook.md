# Setup & Runbook — FieldMind AI

From a clean machine to a running demo.

---

## 1. Prerequisites
- Docker + Docker Compose
- (local dev outside Docker) Python 3.11, Node 20
- API keys: `ANTHROPIC_API_KEY`, `GOOGLE_MAPS_API_KEY`

---

## 2. Environment (`.env`)
Copy `.env.example` → `.env`:
```
# LLM
ANTHROPIC_API_KEY=sk-ant-...
LLM_MODEL_REASONING=claude-sonnet-4-6
LLM_MODEL_FAST=claude-haiku-4-5-20251001
# Maps
GOOGLE_MAPS_API_KEY=...
# Database
POSTGRES_USER=fieldmind
POSTGRES_PASSWORD=change-me
POSTGRES_DB=fieldmind
DATABASE_URL=postgresql+psycopg://fieldmind:change-me@postgres:5432/fieldmind
# Redis / Chroma
REDIS_URL=redis://redis:6379/0
CHROMA_HOST=chroma
CHROMA_PORT=8000
# Auth
JWT_SECRET=change-me-too
JWT_EXPIRE_SECONDS=3600
# Behavior
DEFAULT_WEIGHT_PROFILE=default
CONF_AUTO=0.90
CONF_REVIEW=0.70
OPTIMIZER_SEED=42
TRUCK_ROLL_COST_EUR=230
TZ=UTC
```
Never commit `.env`. The app refuses to start if a required key is missing or a weight profile doesn't sum to 1.0.

---

## 3. Services (`docker-compose.yml`)
Brings up `postgres:16`, `redis:7`, `chromadb/chroma`, `backend` (FastAPI/Uvicorn), `frontend` (Vite). Healthchecks gate startup (backend waits for Postgres/Redis/Chroma healthy).
```bash
docker compose up --build
docker compose logs -f backend
docker compose down -v        # stop + wipe volumes (fresh start)
```

---

## 4. First run
```bash
docker compose up --build -d
docker compose exec backend alembic upgrade head      # schema
docker compose exec backend python -m scripts.seed    # DB + ChromaDB + synthetic alarms
```
`seed.py` is idempotent (truncate-and-reload guarded by a flag) and uses `OPTIMIZER_SEED` for a reproducible demo dataset.

Verify:
```bash
curl localhost:8080/health                      # {"status":"ok"}
curl localhost:8080/api/v1/technicians -H "Authorization: Bearer $TOKEN"
```
- Swagger: `http://localhost:8080/docs`
- Dispatcher dashboard: `http://localhost:5173`
- Technician PWA: `http://localhost:5173/technician`

---

## 5. Smoke test (~2 min)
```bash
# intake (German)
curl -X POST localhost:8080/api/v1/work-orders -H "Authorization: Bearer $TOKEN" \
  -d '{"site_id":"<id>","source_channel":"web","raw_text":"Internet aus, rotes Licht am Glasfaser-Kästchen, zweites Mal diesen Monat."}'
# understand (Agent 1)
curl -X POST localhost:8080/api/v1/work-orders/<wo_id>/understand -H "Authorization: Bearer $TOKEN"
# dispatch (Agent 2)
curl -X POST localhost:8080/api/v1/work-orders/<wo_id>/dispatch -H "Authorization: Bearer $TOKEN"
# confirm
curl -X POST localhost:8080/api/v1/assignments -H "Authorization: Bearer $TOKEN" \
  -d '{"work_order_id":"<wo_id>","technician_id":"<tech_id>","scheduled_start":"2026-06-23T09:00:00Z"}'
# disruption + reschedule (Agent 3)
curl -X POST localhost:8080/api/v1/events/disruption -H "Authorization: Bearer $TOKEN" \
  -d '{"type":"emergency","work_order_id":"<other_wo>","impact_level":"high"}'
curl -X POST localhost:8080/api/v1/reschedule -H "Authorization: Bearer $TOKEN" -d '{"event_id":"<event_id>"}'
```

---

## 6. Tests
```bash
docker compose exec backend pytest -q
docker compose exec backend pytest tests/bug_guards
docker compose exec backend ruff check . && mypy app
```

---

## 7. Troubleshooting

| Symptom | Likely cause | Fix |
|---------|--------------|-----|
| `400` from Anthropic on extraction | Assistant prefill used | Use tool/structured output; remove prefill |
| Extraction sometimes invalid | Schema drift / thin input | Pydantic validate + 1 retry + triage (wired); check tool schema matches `04 §7.1` |
| Dispatch returns empty | All techs infeasible | Expected → check `infeasible_reason`; verify seed has eligible techs in zone |
| Flaky dispatch in tests | Non-deterministic tie-break | Set `OPTIMIZER_SEED`; tie-break by `technician_id` |
| Two assignments on one slot | Lock/index missing | Apply `uq_active_slot`; use `lock:tech:*` |
| Wrong scheduling near shift end | Local vs UTC mix | UTC internally; convert shift times with depot tz |
| Maps 429 / quota | No cache / bursts | Confirm Redis cache hits; haversine fallback engages |
| Backend won't start | Missing env key / weights ≠ 1.0 | By design — read the startup log |
| Alarms don't correlate | Window/zone mismatch | Check synthetic alarms share zone + time window with the tickets |

---

## 8. Production migration notes (not POC)
- Deploy to an EU Azure region (Container Apps + Azure DB for PostgreSQL + Azure Cache for Redis).
- Replace the Redis pub/sub bus with Azure Service Bus (event schema unchanged).
- Pin LLM model IDs; add a Models-API capability check at deploy.
- Add trained SLA-risk/duration models behind a feature flag.
- Turn on the outcomes→weights learning loop.
- Replace synthetic alarms with a real OSS/NMS feed.
- Complete the DPIA; document EU data residency and (for German deployments) the works-council position on technician telemetry.
