"""Before/After baseline (10-POC §4) — the ROI money slide.

Runs two strategies on the *same* job set:
  * Baseline  — greedy FIFO + nearest-available, ignoring skill fit / parts / global balance
                (mimics a human dispatcher working from a whiteboard).
  * FieldMind — the constraint-aware weighted optimizer.
Then computes comparable KPIs (travel, first-time-fix proxy, SLA compliance, utilization,
jobs/tech/day) and the deltas. Grounded in the platform's own computation, not claims.
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from .. import models as m
from ..ai.optimizer import JobInput, TechInput, optimize_batch, score_candidate, DEFAULT_WEIGHTS
from ..geo import LatLng, travel_minutes
from . import dispatch


def _workload(db: Session, vertical: str) -> tuple[list[JobInput], list[TechInput]]:
    open_wos = (db.query(m.WorkOrder)
                .filter(m.WorkOrder.status.in_(["new", "triaged", "assigned"]),
                        m.WorkOrder.vertical == vertical).all())
    jobs = [dispatch.build_job_input(db, wo) for wo in open_wos]
    techs = dispatch.build_candidates(db, vertical)
    return jobs, techs


def _baseline_assign(jobs: list[JobInput], techs: list[TechInput]) -> list[tuple[JobInput, TechInput | None]]:
    """Manual-dispatcher proxy: process jobs FIFO, give each to the closest tech who still
    has spare capacity, ignoring skill/parts/global balance. Capacity is consumed as we go —
    so the near techs fill up early and later jobs get whoever is left (the real bottleneck).
    """
    load = {t.technician_id: t.load_pct for t in techs}
    pairs: list[tuple[JobInput, TechInput | None]] = []
    for j in jobs:
        avail = [t for t in techs if t.available and load[t.technician_id] < 0.95]
        if not avail:
            pairs.append((j, None))
            continue
        t = min(avail, key=lambda t: travel_minutes(LatLng(t.lat, t.lng), LatLng(j.lat, j.lng),
                                                     t.traffic_factor))
        load[t.technician_id] = min(1.0, load[t.technician_id] + j.est_duration_min / (8 * 60))
        pairs.append((j, t))
    return pairs


def _metrics(pairs: list[tuple[JobInput, TechInput | None]]) -> dict:
    if not pairs:
        return {"jobs": 0}
    assigned = [(j, t) for j, t in pairs if t is not None]
    n = len(assigned) or 1
    travels = []
    ftf = 0
    sla_ok = 0
    used_techs = set()
    tech_minutes: dict[str, float] = {}
    for j, t in assigned:
        tr = travel_minutes(LatLng(t.lat, t.lng), LatLng(j.lat, j.lng), t.traffic_factor)
        # nearest-available may lack the part -> depot detour cost, like the real world
        has_parts = all(p in t.van_parts for p in j.required_parts)
        if not has_parts and all(p in t.depot_parts for p in j.required_parts):
            tr += 25.0
        travels.append(tr)
        has_skill = t.skill_levels.get(j.required_skill, 0) >= j.min_level
        if has_skill and has_parts:
            ftf += 1
        finish = tr + j.est_duration_min
        if j.sla_slack_min <= 0 or finish <= j.sla_slack_min:
            sla_ok += 1
        used_techs.add(t.technician_id)
        tech_minutes[t.technician_id] = tech_minutes.get(t.technician_id, 0) + j.est_duration_min + tr

    avg_travel = round(sum(travels) / n, 1)
    util = round(min(1.0, (sum(tech_minutes.values()) / max(1, len(used_techs))) / (8 * 60)), 3)
    jobs_per_tech = round(n / max(1, len(used_techs)), 2)
    return {
        "jobs": len(assigned),
        "unassigned": len(pairs) - len(assigned),
        "avg_travel_min": avg_travel,
        "ftfr_proxy": round(ftf / n, 3),
        "sla_compliance": round(sla_ok / n, 3),
        "utilization": util,
        "jobs_per_tech": jobs_per_tech,
        "techs_used": len(used_techs),
    }


def compare(db: Session, vertical: str) -> dict:
    jobs, techs = _workload(db, vertical)
    if not jobs:
        return {"vertical": vertical, "jobs": 0, "note": "no open work to compare; seed a live queue"}

    # Baseline: FIFO nearest-available with capacity consumed, ignoring constraints
    baseline_pairs = _baseline_assign(jobs, techs)

    # FieldMind: constraint-aware batch optimisation
    batch = optimize_batch(jobs, techs, DEFAULT_WEIGHTS)
    by_tech = {t.technician_id: t for t in techs}
    ai_pairs: list[tuple[JobInput, TechInput | None]] = []
    job_by_id = {j.work_order_id: j for j in jobs}
    for a in batch["assignments"]:
        j = job_by_id[a["work_order_id"]]
        ai_pairs.append((j, by_tech.get(a["technician_id"]) if a.get("technician_id") else None))

    before = _metrics(baseline_pairs)
    after = _metrics(ai_pairs)

    def delta(key: str, pct: bool = False, lower_better: bool = False):
        b, a = before.get(key, 0), after.get(key, 0)
        if pct:
            d = round((a - b) * 100, 1)
            return {"before": b, "after": a, "delta_pts": d}
        if b:
            change = round((a - b) / b * 100, 1)
        else:
            change = 0.0
        return {"before": b, "after": a, "delta_pct": change,
                "improved": (a < b) if lower_better else (a > b)}

    return {
        "vertical": vertical,
        "jobs": len(jobs),
        "solver": batch["solver"],
        "before": before,
        "after": after,
        "deltas": {
            "avg_travel_min": delta("avg_travel_min", lower_better=True),
            "ftfr_proxy": delta("ftfr_proxy", pct=True),
            "sla_compliance": delta("sla_compliance", pct=True),
            "utilization": delta("utilization", pct=True),
            "jobs_per_tech": delta("jobs_per_tech"),
        },
    }
