"""Correlation worker (docs/workers_build §3.4).

Every 30s, scans recent alarms + work orders, clusters them by zone × time
window, and writes a shared parent_incident_id back onto the grouped work orders.
The seeded co-located cluster collapses into ONE incident — "dispatch once, not
fifty times".

Run:  python -m app.workers.correlation_worker
"""
from __future__ import annotations

import time
import uuid
from datetime import datetime, timedelta, timezone

import structlog

from app import models
from app.db import SessionLocal
from app.services.correlation import cluster

log = structlog.get_logger()
SCAN_INTERVAL_S = 30
LOOKBACK = timedelta(minutes=60)


def _site_zone_map(db) -> dict:
    return {s.id: s.zone for s in db.query(models.Site).all()}


def scan_once() -> int:
    with SessionLocal() as db:
        since = datetime.now(timezone.utc) - LOOKBACK
        zones = _site_zone_map(db)

        alarms = [
            {"id": a.id, "zone": a.zone, "raised_at": a.raised_at}
            for a in db.query(models.NetworkAlarm)
            .filter(models.NetworkAlarm.raised_at >= since, models.NetworkAlarm.cleared.is_(False))
            .all()
        ]
        wos = []
        for w in (
            db.query(models.WorkOrder)
            .filter(models.WorkOrder.created_at >= since, models.WorkOrder.parent_incident_id.is_(None))
            .all()
        ):
            pri = (w.understanding or {}).get("priority", {}).get("value")
            wos.append({"id": w.id, "zone": zones.get(w.site_id), "created_at": w.created_at, "priority": pri})

        clusters = cluster(alarms, wos)
        written = 0
        for c in clusters:
            pid = uuid.UUID(c["parent_id"])
            for m in c["members"]:
                if m["kind"] == "wo":
                    w = db.get(models.WorkOrder, m["id"])
                    if w and w.parent_incident_id is None:
                        w.parent_incident_id = pid
                        written += 1
        db.commit()
        if clusters:
            log.info("correlation.clusters_found", n=len(clusters), wos_linked=written)
        return len(clusters)


def main() -> None:
    log.info("correlation_worker.started", interval=SCAN_INTERVAL_S)
    while True:
        try:
            scan_once()
        except Exception:
            log.exception("correlation.failed")
        time.sleep(SCAN_INTERVAL_S)


if __name__ == "__main__":
    main()
