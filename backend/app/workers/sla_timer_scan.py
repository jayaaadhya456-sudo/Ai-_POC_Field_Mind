"""SLA timer scan (docs/workers_build §2.5).

Every 30s, find active assignments at risk of breach and publish a *predictive*
disruption event so Agent 3 can act before the breach lands. Optional for the
first demo (emergency/decline are the must-haves) but completes the event story.

Run:  python -m app.workers.sla_timer_scan
"""
from __future__ import annotations

import time
from datetime import datetime, timezone

import structlog
from sqlalchemy import select

from app import models
from app.db import SessionLocal
from app.services.events import publish_disruption

log = structlog.get_logger()
SCAN_INTERVAL_S = 30
AT_RISK_THRESHOLD_MIN = 60


def scan_once() -> int:
    """Surface assignments whose restore deadline is within the at-risk window."""
    with SessionLocal() as db:
        now = datetime.now(timezone.utc)
        rows = db.execute(
            select(models.Assignment, models.WorkOrder)
            .join(models.WorkOrder, models.WorkOrder.id == models.Assignment.work_order_id)
            .where(models.Assignment.state.in_(("notified", "accepted", "en_route")))
        ).all()
        surfaced = 0
        for a, wo in rows:
            u = wo.understanding or {}
            restore_mins = (u.get("sla_target") or {}).get("restore_mins")
            if not restore_mins or not wo.created_at:
                continue
            deadline = wo.created_at.replace(tzinfo=timezone.utc) if wo.created_at.tzinfo is None else wo.created_at
            slack_mins = (deadline - now).total_seconds() / 60.0 + restore_mins
            # already surfaced? avoid spamming — only fire once per assignment per pass window
            if 0 <= slack_mins <= AT_RISK_THRESHOLD_MIN:
                ev = models.DisruptionEvent(
                    type="delay",
                    technician_id=a.technician_id,
                    work_order_id=a.work_order_id,
                    impact_level="medium",
                    payload={"reason": "sla_at_risk", "slack_mins": round(slack_mins, 1)},
                )
                db.add(ev)
                db.flush()
                publish_disruption(str(ev.id), "delay", {"work_order_id": str(a.work_order_id)})
                surfaced += 1
        db.commit()
        return surfaced


def main() -> None:
    log.info("sla_timer_scan.started", interval=SCAN_INTERVAL_S)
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
