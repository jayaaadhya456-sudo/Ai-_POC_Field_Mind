# TESTING_GUIDE.md

**The test pyramid for FieldMind. What to test, where, and how.**

The decision core has 32 unit tests. To call the application "built end to end" you need three more layers: integration tests against the real database, worker tests that exercise Redis, and a thin E2E smoke that proves the demo flow doesn't drift. This file is the plan.

---

## 1. The pyramid (smallest at the bottom — most tests, fastest, cheapest)

```
              ┌────────────────────────────┐
              │  E2E smoke (Playwright)    │  ~ 3 tests, ~ 30s
              ├────────────────────────────┤
              │  Worker tests              │  ~ 8 tests, ~ 10s
              ├────────────────────────────┤
              │  API integration (TestClient + Postgres) │  ~ 20 tests, ~ 15s
              ├────────────────────────────┤
              │  Bug-guard tests (12)     │  ~ 12 tests, ~ 2s
              ├────────────────────────────┤
              │  Unit tests (already 32)  │  ~ 32 tests, < 1s
              └────────────────────────────┘
```

Run all five layers in CI; run only the bottom three in your tight feedback loop while coding.

---

## 2. Layer 1 — Unit tests (already done)

`tests/test_optimizer.py`, `tests/test_schemas.py`, `tests/test_agents.py`, `tests/test_understanding.py`, `tests/test_state_machine.py` — 32 passing. These cover pure logic and need nothing external. Keep this number going up as you change the decision core.

**Run:** `pytest tests/ -q` from `backend/`.

**Rule:** any new function in `app/optimizer/`, `app/agents/`, or `app/services/assignments.py` needs at least one unit test before the PR merges.

---

## 3. Layer 2 — Bug-guard tests (one per prevention rule)

These are unit tests with a specific purpose: catch the twelve known regression classes from `06_Implementation_Guide.md §3`. They're not coverage — they're tripwires.

Add as `backend/tests/bug_guards/test_<rule>.py`. The mapping:

| Rule | File | Asserts |
|---|---|---|
| #1 Time zones | `test_utc_only.py` | naive datetime in any model field raises |
| #2 LLM JSON | `test_no_prefill.py` | inspecting `llm.py` source — no `prefill=` kwarg present |
| #3 Infeasibility safety | `test_empty_candidates.py` | `recommend([], wo)` returns infeasible_reason, no crash |
| #4 Determinism | `test_repeat_run_identical.py` | same seed + input → byte-identical assignment |
| #5 Double-booking | `test_concurrent_confirm.py` | two threaded POST /assignments → 1 success + 1 409 |
| #6 Maps quota | `test_maps_fallback.py` | mock 5xx from Google → haversine value returned |
| #7 Idempotency | `test_idempotency_key.py` | same `Idempotency-Key` twice → one DB row |
| #8 State machine | `test_illegal_transition.py` | proposed→completed returns 409 |
| #9 Confidence non-null | `test_confidence_default.py` | missing confidence renders as low + flagged |
| #10 Weights sum to 1 | `test_weights_sum.py` | tweak a profile in fixture → import raises |
| #11 Secrets in logs | `test_no_secret_leak.py` | logging the settings object never includes the api_key |
| #12 Migrations only | `test_alembic_clean.py` | `alembic check` reports no drift between models and schema |

**Run:** `pytest tests/bug_guards/ -q`.

**The discipline:** when a bug bites you in dev, ask "which prevention rule failed?" and add a guard. The list of 12 grows; don't let it shrink.

---

## 4. Layer 3 — API integration (FastAPI TestClient + real Postgres)

Tests the endpoints against a real database. Faster than full E2E, slower than unit. Catches schema/migration drift, ORM bugs, and the gluing of the routers.

### 4.1 Test database setup

`backend/tests/conftest.py`:

```python
import os, pytest
os.environ.setdefault("DATABASE_URL",
    "postgresql+psycopg://fieldmind:change-me@localhost:5432/fieldmind_test")
os.environ.setdefault("LLM_MODE", "stub")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/9")

from sqlalchemy import create_engine, text
from app.db import Base, engine
from app import models  # ensure all models registered


@pytest.fixture(scope="session", autouse=True)
def _setup_database():
    Base.metadata.drop_all(engine())
    Base.metadata.create_all(engine())
    yield


@pytest.fixture(autouse=True)
def _truncate_between_tests():
    with engine().connect() as c:
        for t in reversed(Base.metadata.sorted_tables):
            c.execute(text(f"TRUNCATE {t.name} CASCADE"))
        c.commit()
```

Create the test database once: `createdb -U fieldmind fieldmind_test`.

### 4.2 The integration tests

`backend/tests/integration/test_workflow.py`:

```python
from fastapi.testclient import TestClient
from app.main import app
from tests.factories import make_site, make_technician, make_skills

client = TestClient(app, headers={"Authorization": "Bearer test"})

def test_happy_path_intake_to_understand_to_dispatch():
    site = make_site(zone="DE-MUC-01", customer_tier="banking")
    make_skills(["FTTH_CERTIFIED", "OTDR"])
    make_technician(zone="DE-MUC-01", skills=["FTTH_CERTIFIED", "OTDR"])

    # intake
    r = client.post("/api/v1/work-orders", json={
        "site_id": str(site.id), "source_channel": "web",
        "raw_text": "Internet aus, rotes Licht am Glasfaser-Kästchen.",
    })
    assert r.status_code == 201
    wo_id = r.json()["work_order_id"]

    # understand
    r = client.post(f"/api/v1/work-orders/{wo_id}/understand")
    assert r.status_code == 200
    assert r.json()["routing_decision"] in ("auto_proceed", "dispatcher_review")

    # dispatch
    r = client.post(f"/api/v1/work-orders/{wo_id}/dispatch", json={})
    body = r.json()
    assert body["recommendations"], "should have at least one eligible technician"
    assert body["recommendations"][0]["dispatch_score"] > 0
    assert body["recommendations"][0]["reason"], "explanation must be populated"


def test_slot_lock_409():
    # ... two parallel /assignments on the same (tech, slot)
    ...


def test_idempotent_intake():
    headers = {"Idempotency-Key": "abc-123"}
    body = {"site_id": "...", "source_channel": "web", "raw_text": "x"}
    r1 = client.post("/api/v1/work-orders", json=body, headers=headers)
    r2 = client.post("/api/v1/work-orders", json=body, headers=headers)
    assert r1.json()["work_order_id"] == r2.json()["work_order_id"]
```

A factories module (`tests/factories.py`) gives you `make_site`, `make_technician`, `make_skills` — small builder functions that create entities in the truncated DB without needing the full seed.

**Run:** `pytest tests/integration/ -q`.

---

## 5. Layer 4 — Worker tests

The two workers from `EVENT_AND_CORRELATION_WORKERS.md` need their own tests because they sit outside the request cycle.

### 5.1 Correlation worker

`backend/tests/test_correlation.py`:

```python
from datetime import datetime, timezone, timedelta
from app.services.correlation import cluster

def _ts(off): return datetime.now(timezone.utc) + timedelta(minutes=off)

def test_8_colocated_alarms_form_one_cluster():
    alarms = [{"id": f"a{i}", "zone": "DE-MUC-01", "raised_at": _ts(i)}
              for i in range(8)]
    out = cluster(alarms, work_orders=[])
    assert len(out) == 1
    assert out[0]["alarm_count"] == 8
    assert out[0]["major"] is True

def test_two_zones_do_not_merge():
    alarms = [{"id": "a1", "zone": "DE-MUC-01", "raised_at": _ts(0)},
              {"id": "a2", "zone": "FR-PAR-04", "raised_at": _ts(0)}]
    out = cluster(alarms, work_orders=[])
    assert out == []   # both singletons; cluster() filters out len-1 groups

def test_p1_with_three_alarms_is_major():
    alarms = [{"id": f"a{i}", "zone": "Z1", "raised_at": _ts(i)} for i in range(3)]
    wos = [{"id": "w1", "zone": "Z1", "created_at": _ts(1), "priority": "P1"}]
    out = cluster(alarms, wos)
    assert len(out) == 1 and out[0]["major"] is True
```

### 5.2 Disruption worker

`backend/tests/test_disruption_worker.py`:

```python
import json, time, threading, uuid
import redis
from app.workers.disruption_worker import _handle
from tests.factories import make_disruption_event

def test_handle_creates_reschedule_run():
    ev = make_disruption_event(type_="emergency")
    _handle({"event_id": str(ev.id), "type": "emergency",
             "payload": {"work_order_id": str(ev.work_order_id)}})
    # assert: a reschedule_runs row exists for this event
    ...

def test_redis_publish_reaches_subscriber():
    """Integration: publishing on the channel actually invokes _handle."""
    r = redis.from_url("redis://localhost:6379/9", decode_responses=True)
    # start worker in a thread; publish; assert handler fired (use a queue or shared flag)
    ...
```

**Run:** `pytest tests/test_correlation.py tests/test_disruption_worker.py -q`.

---

## 6. Layer 5 — E2E smoke (Playwright, thin)

Three tests. Just enough to ensure the demo path doesn't drift. Not where you put coverage — where you put confidence.

`frontend/tests/smoke.e2e.ts`:

```ts
import { test, expect } from "@playwright/test";

test("dispatcher: queue → understanding → dispatch → confirm", async ({ page }) => {
  await page.goto("/login");
  await page.fill('[name=email]', "demo@fieldmind.local");
  await page.fill('[name=password]', "demo");
  await page.click('button[type=submit]');

  await expect(page).toHaveURL(/queue/);
  await page.click('[data-test="queue-row"]:first-child');
  await expect(page.locator('text=/Network impact|Netzauswirkung/')).toBeVisible();
  await page.click('text=Confirm');
  await expect(page).toHaveURL(/dispatch/);
  await page.click('[data-test="confirm-top"]');
  await expect(page.locator('text=Assignment confirmed')).toBeVisible();
});

test("technician: accept advances the stepper", async ({ page }) => { /* ... */ });

test("dispatcher: emergency yields 3 options", async ({ page, request }) => { /* ... */ });
```

**Run:** `npx playwright test`.

Run E2E only in CI on a known seed — flaky locally because of the full stack dependency. Use `data-test` attributes for selectors; **never** select by text in three languages.

---

## 7. The determinism guard (one specific test that protects the demo)

`backend/tests/test_demo_determinism.py`:

```python
"""Run the seeded demo flow twice with OPTIMIZER_SEED=42; assertions:
the same work order picks the same technician with the same score."""
import os, hashlib, json
os.environ["OPTIMIZER_SEED"] = "42"

from app.agents.dispatch import run_dispatch
from app.services.maps import haversine_eta
from tests.factories import fixed_demo_wo, fixed_demo_techs

def test_demo_dispatch_is_deterministic():
    wo = fixed_demo_wo()
    techs = fixed_demo_techs()
    a = run_dispatch(wo, techs, eta_fn=haversine_eta)
    b = run_dispatch(wo, techs, eta_fn=haversine_eta)
    assert a["recommendations"][0]["technician_id"] == b["recommendations"][0]["technician_id"]
    assert a["recommendations"][0]["dispatch_score"] == b["recommendations"][0]["dispatch_score"]
```

If this breaks, the demo is no longer reproducible. Treat it like a build break.

---

## 8. CI configuration

GitHub Actions `.github/workflows/ci.yml` (sketch):

```yaml
name: ci
on: [push, pull_request]
jobs:
  backend:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:16
        env: { POSTGRES_USER: fieldmind, POSTGRES_PASSWORD: change-me, POSTGRES_DB: fieldmind_test }
        ports: ["5432:5432"]
        options: --health-cmd pg_isready
      redis:
        image: redis:7
        ports: ["6379:6379"]
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.11" }
      - run: pip install -r backend/requirements.txt
      - run: cd backend && pytest tests/ -q
      - run: cd backend && ruff check . && mypy app
  frontend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: "20" }
      - run: cd frontend && npm ci && npm run build && npx playwright install --with-deps && npx playwright test
```

CI runs all five layers. Locally, the first three are enough for the inner loop.

---

## 9. Coverage targets (sanity numbers, not goals)

| Module | Target | Why |
|---|---|---|
| `app/optimizer/` | ≥ 95% | the decision core — bugs here break the product |
| `app/agents/` | ≥ 85% | orchestration, mostly stubs in tests |
| `app/services/` | ≥ 70% | network/LLM mocked |
| `app/main.py` | ≥ 60% | covered mostly through integration tests |
| Frontend | not measured | E2E smoke is the line; tests are too brittle to chase % |

The aim isn't a coverage number. The aim is: when a test goes red, you know what's broken and why.

---

## 10. Exit criterion

- `pytest` all layers green, < 60 s total locally.
- `npx playwright test` green in CI.
- The determinism guard has been green for the last 10 commits.
- Every one of the 12 bug‑prevention rules has at least one guard test.

When that's true, the application is **end to end tested**.
