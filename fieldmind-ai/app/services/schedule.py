"""Route sequencing (FR-4.3, FR-8.4).

After assignment, each technician's open jobs are ordered into a route (nearest-neighbour
insertion from their current location) and given cumulative scheduled start/end times. This
powers the per-technician schedule/Gantt and realistic ETAs. The optimizer (optimizer.py)
chooses *who*; this orders *when*.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from .. import models as m
from ..geo import LatLng, travel_minutes

ACTIVE = ["assigned", "accepted", "en_route", "on_site", "in_progress", "paused"]


def sequence_route(db: Session, tech_id: str, now: datetime | None = None) -> list[dict]:
    now = now or datetime.now(timezone.utc)
    tech = db.get(m.Technician, tech_id)
    if not tech:
        return []
    jobs = (db.query(m.WorkOrder)
            .filter(m.WorkOrder.assigned_tech_id == tech_id, m.WorkOrder.status.in_(ACTIVE)).all())
    if not jobs:
        return []
    from ..services.dispatch import _traffic_factor

    # nearest-neighbour ordering from the tech's current position
    remaining = list(jobs)
    cur = LatLng(tech.cur_lat, tech.cur_lng)
    cursor = now
    ordered: list[dict] = []
    seq = 1
    while remaining:
        locs = {j.id: db.get(m.ServiceLocation, j.location_id) for j in remaining}
        nxt = min(remaining, key=lambda j: travel_minutes(
            cur, LatLng(locs[j.id].lat, locs[j.id].lng), _traffic_factor(locs[j.id].zone)))
        loc = locs[nxt.id]
        travel = travel_minutes(cur, LatLng(loc.lat, loc.lng), _traffic_factor(loc.zone))
        start = cursor + timedelta(minutes=travel)
        end = start + timedelta(minutes=nxt.est_duration_min)
        nxt.route_seq = seq
        nxt.scheduled_start = start
        nxt.scheduled_end = end
        ordered.append({
            "work_order_id": nxt.id, "wo_number": nxt.wo_number, "seq": seq,
            "priority": nxt.priority, "travel_min": round(travel, 1),
            "scheduled_start": start.isoformat(), "scheduled_end": end.isoformat(),
            "est_duration_min": nxt.est_duration_min,
            "sla_due_at": nxt.sla_due_at.isoformat() if nxt.sla_due_at else None,
            "address": loc.address,
        })
        cur = LatLng(loc.lat, loc.lng)
        cursor = end
        remaining.remove(nxt)
        seq += 1
    db.commit()
    return ordered


def board_schedule(db: Session) -> list[dict]:
    """Per-technician routes for the Gantt board — only techs with assigned work."""
    tech_ids = [r[0] for r in db.query(m.WorkOrder.assigned_tech_id)
                .filter(m.WorkOrder.assigned_tech_id.isnot(None),
                        m.WorkOrder.status.in_(ACTIVE)).distinct().all()]
    out = []
    for tid in tech_ids:
        tech = db.get(m.Technician, tid)
        route = sequence_route(db, tid)
        if route:
            out.append({"technician_id": tid, "technician_name": tech.name,
                        "zone": tech.zone, "route": route})
    return out
