"""Disruption worker (docs/workers_build §2.4).

Subscribes to events:disruption, runs Agent 3 over the affected slice, and
persists the reschedule_runs row. Robust to Redis disconnects (exponential
backoff). Idempotent: one reschedule run per disruption event.

Run:  python -m app.workers.disruption_worker
"""
from __future__ import annotations

import json
import signal
import time
import uuid
from datetime import datetime, timedelta, timezone

import redis
import structlog
from sqlalchemy import select

from app import models, repo
from app.agents.reschedule import run_reschedule
from app.config import settings
from app.db import SessionLocal
from app.services.llm import build_explain_fn
from app.services.maps import eta_fn_factory

log = structlog.get_logger()
CHANNEL = "events:disruption"
RECONNECT_BACKOFF = [1, 2, 5, 10, 30]

_running = True


def _stop(*_):
    global _running
    _running = False


signal.signal(signal.SIGINT, _stop)
try:
    signal.signal(signal.SIGTERM, _stop)
except (ValueError, AttributeError):  # SIGTERM not available on some Windows shells
    pass


def _affected_slice(db, ev: models.DisruptionEvent) -> list[dict]:
    wos: list[models.WorkOrder] = []
    seen: set = set()
    if ev.work_order_id:
        wo = db.get(models.WorkOrder, ev.work_order_id)
        if wo:
            wos.append(wo)
            seen.add(wo.id)
    zone = None
    if wos:
        site = db.get(models.Site, wos[0].site_id)
        zone = site.zone if site else None
    if zone:
        cutoff = datetime.now(timezone.utc) - timedelta(hours=8)
        others = db.execute(
            select(models.WorkOrder)
            .join(models.Site, models.Site.id == models.WorkOrder.site_id)
            .where(
                models.Site.zone == zone,
                models.WorkOrder.status.in_(("understood", "dispatched")),
                models.WorkOrder.created_at >= cutoff,
            )
            .limit(6)
        ).scalars().all()
        for w in others:
            if w.id not in seen:
                wos.append(w)
                seen.add(w.id)
    return [repo.build_wo_dict(db, w) for w in wos]


def _handle(event: dict) -> None:
    """Process one disruption: load slice, re-optimise, persist options."""
    with SessionLocal() as db:
        try:
            ev = db.get(models.DisruptionEvent, uuid.UUID(event["event_id"]))
            if not ev:
                log.info("disruption.unknown_event", event=event)
                return
            # idempotency: one run per event
            existing = db.execute(
                select(models.RescheduleRun).where(models.RescheduleRun.event_id == ev.id)
            ).first()
            if existing:
                log.info("disruption.already_handled", event_id=str(ev.id))
                return

            affected = _affected_slice(db, ev)
            if not affected:
                log.info("disruption.no_affected_slice", event=event)
                return
            techs = repo.load_candidate_techs(db, affected[0]["zone"])
            eta_fn = eta_fn_factory(settings.use_google_maps, settings.google_maps_api_key)
            explain_fn = build_explain_fn(settings.llm_model_fast, settings.llm_mode) if settings.llm_mode == "anthropic" else None
            result = run_reschedule(affected, techs, eta_fn=eta_fn, explain_fn=explain_fn)
            db.add(models.RescheduleRun(event_id=ev.id, options=result))
            db.commit()
            log.info("disruption.handled", event_id=str(ev.id), options=len(result["options"]))
        except Exception:
            log.exception("disruption.handler_failed", event=event)
            db.rollback()


def main() -> None:
    delay_idx = 0
    while _running:
        try:
            r = redis.from_url(settings.redis_url, decode_responses=True)
            pubsub = r.pubsub(ignore_subscribe_messages=True)
            pubsub.subscribe(CHANNEL)
            log.info("disruption_worker.subscribed", channel=CHANNEL)
            delay_idx = 0
            for msg in pubsub.listen():
                if not _running:
                    break
                if msg["type"] != "message":
                    continue
                try:
                    _handle(json.loads(msg["data"]))
                except Exception:
                    log.exception("disruption.bad_message", raw=str(msg["data"])[:200])
        except redis.ConnectionError:
            wait = RECONNECT_BACKOFF[min(delay_idx, len(RECONNECT_BACKOFF) - 1)]
            log.warning("disruption_worker.disconnected", retry_in=wait)
            time.sleep(wait)
            delay_idx += 1
        except Exception:
            log.exception("disruption_worker.fatal")
            time.sleep(5)
    log.info("disruption_worker.stopped")


if __name__ == "__main__":
    main()
