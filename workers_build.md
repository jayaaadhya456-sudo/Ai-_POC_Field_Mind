# EVENT_AND_CORRELATION_WORKERS.md

**The two backend workers that make Agent 3 and major‑incident detection real.**

These sit outside the request/response cycle: they're long‑running Python processes that subscribe to Redis and react to events. The design docs flagged them as 🟧 specified, not built. This file is the implementation guide.

---

## 1. What you're building, and why two workers

Two separate worker processes, each with a single responsibility:

| Worker | Reacts to | Acts on | Outputs |
|---|---|---|---|
| **Disruption worker** | technician declines, GPS pings, SLA timer ticks, manual emergency events | a Redis pub/sub channel + a periodic SLA‑timer scan | `disruption_events` rows + a reschedule‑run that Agent 3 produces |
| **Correlation worker** | new `network_alarms` and new `work_orders` | a periodic scan over recent rows by zone × time × topology | `parent_incident_id` set on grouped rows + a major‑incident flag |

They're separate processes for three reasons. One: different cadences (disruption is event‑driven; correlation is a periodic sweep). Two: a bug in one shouldn't crash the other. Three: they scale differently in production (the disruption worker is hotter).

**Local POC architecture:**

```
   FastAPI (main.py)  ──publish──►   Redis pub/sub channel "events:disruption"
        ▲                                          │
        │                                          ▼
        │                          Disruption worker (subscriber)
        │                                          │
        │                                          ▼
        │                          Agent 3 re‑optimisation
        │                                          │
        │                                          ▼
        └────────  reschedule_runs row + (later) websocket push to UI

   Correlation worker  ─── periodic SQL scan every 30s ───► parent_incident_id
```

---

## 2. Disruption worker

### 2.1 Event taxonomy

The seven event types from `01_POC_Feature_Development.md §4.4`:

| Type | Source | Trigger logic |
|---|---|---|
| `emergency` | manual `POST /events/disruption` | always fires |
| `decline` | PWA Decline button | `PATCH /assignments/{id}/status` → `declined` |
| `no_ack` | timeout | assignment in `notified` state > N minutes |
| `delay` | GPS ping | tech ETA vs scheduled start drifts > 15 min |
| `absence` | tech profile | shift marker set to absent |
| `overrun` | GPS + status | on‑site duration > est_duration × 1.5 |
| `traffic` | Maps recompute | live ETA jumps > 30% over cached value |

For the POC, **emergency**, **decline**, and **no_ack** are the three that absolutely must work — they drive the demo. The rest can be stubbed and added as time allows.

### 2.2 File layout

```
backend/app/
  workers/
    __init__.py
    disruption_worker.py     # the subscriber loop
    sla_timer_scan.py        # periodic SLA‑timer sweep
  services/
    events.py                # publish helpers (used by main.py)
```

### 2.3 `services/events.py` — the publish side

```python
"""Disruption event publishing. Called from main.py when a disruption is detected
inline (e.g., during PATCH /assignments/{id}/status -> declined)."""
from __future__ import annotations
import json
import redis
from app.config import settings

CHANNEL = "events:disruption"
_client = None

def _redis():
    global _client
    if _client is None:
        _client = redis.from_url(settings.redis_url, decode_responses=True)
    return _client

def publish_disruption(event_id: str, type_: str, payload: dict) -> int:
    """Publish a disruption event. Returns the number of subscribers that got it."""
    msg = json.dumps({"event_id": event_id, "type": type_, "payload": payload})
    return _redis().publish(CHANNEL, msg)
```

### 2.4 `workers/disruption_worker.py` — the subscriber

```python
"""Disruption worker. Subscribes to events:disruption, runs Agent 3 over the
affected slice, persists the reschedule_runs row. Robust to Redis disconnects."""
from __future__ import annotations
import json, time, signal, sys, uuid
import redis
import structlog
from sqlalchemy import select
from app.config import settings
from app.db import SessionLocal
from app import models
from app.services.maps import eta_fn_factory
from app.services.llm import build_explain_fn
from app.agents.reschedule import run_reschedule

log = structlog.get_logger()
CHANNEL = "events:disruption"
RECONNECT_BACKOFF = [1, 2, 5, 10, 30]   # seconds

_running = True
def _stop(*_): global _running; _running = False
signal.signal(signal.SIGINT, _stop); signal.signal(signal.SIGTERM, _stop)


def _handle(event: dict) -> None:
    """Process one disruption: load affected slice, re-optimise, persist options."""
    db = SessionLocal()()
    try:
        wo_id = event.get("payload", {}).get("work_order_id")
        affected = _affected_slice(db, wo_id)
        if not affected:
            log.info("disruption.no_affected_slice", event=event)
            return
        techs = _candidate_techs(db, affected)
        eta_fn = eta_fn_factory(settings.use_google_maps, settings.google_maps_api_key)
        explain_fn = build_explain_fn(settings.llm_model_fast, settings.llm_mode)
        result = run_reschedule(affected, techs, eta_fn=eta_fn, explain_fn=explain_fn)
        run = models.RescheduleRun(event_id=uuid.UUID(event["event_id"]), options=result)
        db.add(run); db.commit()
        log.info("disruption.handled", event_id=event["event_id"], options=len(result["options"]))
    except Exception:
        log.exception("disruption.handler_failed", event=event)
        db.rollback()
    finally:
        db.close()


def _affected_slice(db, wo_id: str | None) -> list[dict]:
    """Minimal affected slice: the WO itself + any conflicting assignments today."""
    # implementation: load the WO + same-zone open WOs in the next 4 hours
    # (kept compact; flesh out once you see real data)
    ...


def _candidate_techs(db, affected_wos: list[dict]) -> list[dict]:
    """All active techs in the affected zones, transformed to optimiser dicts."""
    ...


def main():
    delay_idx = 0
    while _running:
        try:
            r = redis.from_url(settings.redis_url, decode_responses=True)
            pubsub = r.pubsub(ignore_subscribe_messages=True)
            pubsub.subscribe(CHANNEL)
            log.info("disruption_worker.subscribed", channel=CHANNEL)
            delay_idx = 0
            for msg in pubsub.listen():
                if not _running: break
                if msg["type"] != "message": continue
                try:
                    event = json.loads(msg["data"])
                    _handle(event)
                except Exception:
                    log.exception("disruption.bad_message", raw=msg["data"][:200])
        except redis.ConnectionError:
            wait = RECONNECT_BACKOFF[min(delay_idx, len(RECONNECT_BACKOFF) - 1)]
            log.warning("disruption_worker.disconnected", retry_in=wait)
            time.sleep(wait); delay_idx += 1
        except Exception:
            log.exception("disruption_worker.fatal")
            time.sleep(5)
    log.info("disruption_worker.stopped")


if __name__ == "__main__":
    main()
```

### 2.5 `workers/sla_timer_scan.py` — the periodic sweep

```python
"""SLA timer scan. Every 30s, find assignments at risk of breach and publish a
predictive disruption event so Agent 3 can act before the breach lands."""
from __future__ import annotations
import time, uuid
from datetime import datetime, timezone, timedelta
import structlog
from app.db import SessionLocal
from app import models
from app.services.events import publish_disruption

log = structlog.get_logger()
SCAN_INTERVAL_S = 30
AT_RISK_THRESHOLD_MIN = 60   # surface when < 60 min of slack remains


def scan_once() -> int:
    """Return the number of at-risk assignments surfaced this pass."""
    db = SessionLocal()()
    try:
        now = datetime.now(timezone.utc)
        # find active assignments whose deadline is within the at-risk window
        rows = db.execute(...).all()  # see implementation notes
        surfaced = 0
        for a in rows:
            ev = models.DisruptionEvent(type="delay", work_order_id=a.work_order_id,
                                        impact_level="medium",
                                        payload={"reason": "sla_at_risk", "slack_mins": a.slack})
            db.add(ev); db.flush()
            publish_disruption(str(ev.id), "delay", {"work_order_id": str(a.work_order_id)})
            surfaced += 1
        db.commit()
        return surfaced
    finally:
        db.close()


def main():
    while True:
        try:
            n = scan_once()
            if n:
                log.info("sla_timer_scan.surfaced", n=n)
        except Exception:
            log.exception("sla_timer_scan.failed")
        time.sleep(SCAN_INTERVAL_S)


if __name__ == "__main__":
    main()
```

### 2.6 Running the workers

In separate terminals:

```bash
source backend/.venv/bin/activate
python -m app.workers.disruption_worker     # terminal 2
python -m app.workers.sla_timer_scan        # terminal 3 (optional for first demo)
```

For convenience, a `Procfile` to launch all three with [foreman](https://github.com/strongloop/node-foreman) or [honcho](https://github.com/nickstenning/honcho):

```
api:    uvicorn app.main:app --port 8080
events: python -m app.workers.disruption_worker
sla:    python -m app.workers.sla_timer_scan
```

`honcho start` brings everything up; `Ctrl-C` brings everything down.

---

## 3. Correlation worker

### 3.1 What the algorithm does

Group `(work_orders, network_alarms)` rows that are likely to be the same underlying incident, set their `parent_incident_id` to a shared UUID, and raise a major‑incident flag when the cluster crosses a threshold.

**Grouping rule (POC):** items belong to the same incident if they share:

1. **Zone** (`zone` field on the site / alarm).
2. **Time window** — raised within ±5 minutes of each other.
3. **Topology hint** — same upstream OLT or backhaul site if known (POC: same zone is a reasonable proxy).

**Major‑incident threshold:** `alarm_count ≥ 5` **OR** (`alarm_count ≥ 3` AND any linked WO is P1).

### 3.2 File

```
backend/app/
  workers/
    correlation_worker.py
  services/
    correlation.py
```

### 3.3 `services/correlation.py` — the algorithm

```python
"""Alarm/ticket correlation. Pure function over recent rows -> grouped clusters."""
from __future__ import annotations
import uuid
from datetime import datetime, timedelta, timezone

WINDOW = timedelta(minutes=5)
MAJOR_ALARM_COUNT = 5
MAJOR_WITH_P1 = 3


def cluster(alarms: list[dict], work_orders: list[dict]) -> list[dict]:
    """Return [{parent_id, members: [{kind, id}], major: bool}, ...]"""
    items = (
        [{"kind": "alarm", "id": a["id"], "zone": a["zone"],
          "ts": a["raised_at"], "priority": None} for a in alarms] +
        [{"kind": "wo", "id": w["id"], "zone": w["zone"],
          "ts": w["created_at"], "priority": w.get("priority")} for w in work_orders]
    )
    items.sort(key=lambda x: (x["zone"], x["ts"]))
    clusters: list[list[dict]] = []
    for item in items:
        attached = False
        for c in clusters:
            if c[0]["zone"] == item["zone"] and abs(c[0]["ts"] - item["ts"]) <= WINDOW:
                c.append(item); attached = True; break
        if not attached:
            clusters.append([item])
    return [_finalise(c) for c in clusters if len(c) > 1]


def _finalise(c: list[dict]) -> dict:
    n_alarms = sum(1 for x in c if x["kind"] == "alarm")
    has_p1 = any(x.get("priority") == "P1" for x in c)
    major = n_alarms >= MAJOR_ALARM_COUNT or (n_alarms >= MAJOR_WITH_P1 and has_p1)
    return {"parent_id": str(uuid.uuid4()), "members": c, "major": major,
            "alarm_count": n_alarms}
```

This is the implementation referenced in the test suite (`tests/test_correlation.py` from `TESTING_GUIDE.md`).

### 3.4 `workers/correlation_worker.py` — the loop

```python
"""Correlation worker. Every 30s, scans recent alarms + work orders, clusters
them, and writes parent_incident_id back."""
from __future__ import annotations
import time, uuid
from datetime import datetime, timedelta, timezone
import structlog
from app.db import SessionLocal
from app import models
from app.services.correlation import cluster

log = structlog.get_logger()
SCAN_INTERVAL_S = 30
LOOKBACK = timedelta(minutes=30)


def scan_once() -> int:
    db = SessionLocal()()
    try:
        since = datetime.now(timezone.utc) - LOOKBACK
        alarms = [_a(a) for a in db.query(models.NetworkAlarm).filter(
            models.NetworkAlarm.raised_at >= since,
            models.NetworkAlarm.cleared.is_(False)).all()]
        wos = [_w(w) for w in db.query(models.WorkOrder).filter(
            models.WorkOrder.created_at >= since,
            models.WorkOrder.parent_incident_id.is_(None)).all()]
        clusters = cluster(alarms, wos)
        for c in clusters:
            pid = uuid.UUID(c["parent_id"])
            for m in c["members"]:
                if m["kind"] == "alarm":
                    a = db.get(models.NetworkAlarm, m["id"]); a.site_id  # noqa
                elif m["kind"] == "wo":
                    w = db.get(models.WorkOrder, m["id"]); w.parent_incident_id = pid
            db.commit()
        return len(clusters)
    finally:
        db.close()


def _a(a):  return {"id": a.id, "zone": a.zone, "raised_at": a.raised_at}
def _w(w):
    pri = (w.understanding or {}).get("priority", {}).get("value")
    return {"id": w.id, "zone": _site_zone(w), "created_at": w.created_at, "priority": pri}
def _site_zone(w):  # cached helper in real code
    from app.db import SessionLocal
    db = SessionLocal()(); s = db.get(models.Site, w.site_id); db.close(); return s.zone


def main():
    while True:
        try:
            n = scan_once()
            if n: log.info("correlation.clusters_found", n=n)
        except Exception:
            log.exception("correlation.failed")
        time.sleep(SCAN_INTERVAL_S)


if __name__ == "__main__":
    main()
```

---

## 4. The `GET /incidents` endpoint

Used by the Incidents screen on the dispatcher dashboard. Add to `main.py`:

```python
@app.get("/api/v1/incidents", dependencies=[Depends(auth)])
def list_incidents(db: Session = Depends(get_db)):
    rows = db.execute(text("""
        SELECT parent_incident_id, count(*) AS ticket_count,
               max(created_at) AS latest
        FROM work_orders
        WHERE parent_incident_id IS NOT NULL
        GROUP BY parent_incident_id
        ORDER BY latest DESC
    """)).fetchall()
    return [{"parent_id": str(r[0]), "tickets": r[1], "latest": r[2].isoformat()}
            for r in rows]
```

---

## 5. Bringing it all together

Updated `Procfile`:

```
api:    uvicorn app.main:app --port 8080
events: python -m app.workers.disruption_worker
sla:    python -m app.workers.sla_timer_scan
corr:   python -m app.workers.correlation_worker
```

Start the lot with `honcho start`. The frontend polls `/incidents` and the reschedule‑runs endpoint to surface what the workers produce.

---

## 6. Tests

In `TESTING_GUIDE.md §5`, there's a dedicated section for worker tests:

- **Unit test for the correlation algorithm** — pass synthetic `(alarms, work_orders)`, assert clusters and major‑flag.
- **Worker integration test** — `publish_disruption` synthetic event, assert a `reschedule_runs` row lands within 5 s.
- **No‑duplicate test** — publish the same event twice, assert only one reschedule run is created (idempotency).

---

## 7. Production migration notes

Two of the three workers swap shape in production; one stays the same.

| Worker | POC | Production |
|---|---|---|
| Disruption (subscriber) | Redis pub/sub + reconnect | Azure Service Bus queue with delivery guarantee, dead‑letter, replay |
| SLA timer scan | 30s SQL sweep | same pattern, scaled with a leader election |
| Correlation | 30s SQL sweep | streaming join on a real OSS/NOC feed |

The **event schema** does not change — that's the discipline. You're swapping the transport, not the contract.

---

## 8. Exit criteria for this milestone (M4 + M5 of `BUILD_PLAN.md`)

- Run `honcho start`. All four processes come up clean.
- `POST /api/v1/events/disruption` with type `emergency` → a `reschedule_runs` row appears within 2 s with 2–3 options.
- The seeded 8‑alarm cluster collapses into ONE `parent_incident_id` within 30 s of starting the correlation worker.
- Killing `redis-server` and restarting it: the disruption worker reconnects with backoff and resumes (check `log` for `disruption_worker.subscribed` reappearing).

When all four pass, Agent 3 is real and the major‑incident view has data.
