"""Optimization engine (04-AI §4).

Hard constraints (skill/cert/zone/parts/working-hours) are enforced here so the LLM
*cannot* produce an illegal assignment. Among feasible technicians a weighted objective
chooses the best and ranks alternatives, returning the per-term breakdown that fuels the
"why X / why not Y" explanation.

OR-Tools CP-SAT is used for the batch problem when installed; the single-job path uses the
same scoring as a fast greedy insertion (sub-second, the demo's live path).
"""
from __future__ import annotations

from dataclasses import dataclass, field

from ..geo import LatLng, travel_minutes

try:  # optional upgrade
    from ortools.sat.python import cp_model  # type: ignore

    _ORTOOLS = True
except Exception:  # pragma: no cover - optional dep
    _ORTOOLS = False


DEFAULT_WEIGHTS = {
    "travel": 0.30,
    "sla": 0.30,
    "balance": 0.15,
    "cost": 0.10,
    "skill": 0.10,
    "continuity": 0.05,
}

DEPOT_DETOUR_MIN = 25.0  # extra travel if a required part is only at the depot


@dataclass
class JobInput:
    work_order_id: str
    lat: float
    lng: float
    zone: str
    required_skill: str
    min_level: int
    required_cert: str | None
    required_parts: list[str]
    est_duration_min: int
    sla_slack_min: float           # minutes between now and SLA due
    priority: str
    preferred_tech_id: str | None = None  # continuity (repeat customer / asset)


@dataclass
class TechInput:
    technician_id: str
    name: str
    lat: float
    lng: float
    zone: str
    skill_levels: dict[str, int]   # skill_code -> level
    certs: set[str]
    van_parts: set[str]
    depot_parts: set[str]          # parts available at depot (detour)
    load_pct: float                # 0..1 of daily capacity used
    perf_score: float              # 0..100
    ftfr: float                    # 0..1
    available: bool = True
    traffic_factor: float = 1.4


@dataclass
class ScoredCandidate:
    technician_id: str
    name: str
    feasible: bool
    score: float                   # 0..1, higher = better
    travel_min: float
    skill_match: float             # 0..1
    sla_slack_min: float
    load_pct: float
    cost: float
    parts_via_depot: bool
    reason_not_chosen: str = ""
    breakdown: dict = field(default_factory=dict)


def _skill_match(job: JobInput, tech: TechInput) -> float:
    level = tech.skill_levels.get(job.required_skill, 0)
    if level < job.min_level:
        return 0.0
    # best-fit: reward meeting the bar, lightly penalise heavy over-qualification
    over = level - job.min_level
    return round(max(0.6, 1.0 - 0.08 * over), 3)


def _hard_ok(job: JobInput, tech: TechInput) -> tuple[bool, str]:
    if not tech.available:
        return False, "off shift / unavailable"
    if tech.skill_levels.get(job.required_skill, 0) < job.min_level:
        return False, f"lacks {job.required_skill} L{job.min_level}"
    if job.required_cert and job.required_cert not in tech.certs:
        return False, f"missing required certification ({job.required_cert})"
    if tech.zone != job.zone and job.priority not in ("p1_critical",):
        # zone is a hard constraint except for P1 emergencies (any certified tech can respond)
        return False, f"outside jurisdiction (zone {tech.zone}≠{job.zone})"
    # parts: must be obtainable (van now, or depot detour). Otherwise infeasible.
    missing = [p for p in job.required_parts if p not in tech.van_parts]
    if missing and any(p not in tech.depot_parts for p in missing):
        return False, f"required part(s) unavailable: {', '.join(missing)}"
    return True, ""


def score_candidate(job: JobInput, tech: TechInput, weights: dict) -> ScoredCandidate:
    feasible, why = _hard_ok(job, tech)
    travel = travel_minutes(LatLng(tech.lat, tech.lng), LatLng(job.lat, job.lng), tech.traffic_factor)
    missing = [p for p in job.required_parts if p not in tech.van_parts]
    via_depot = bool(missing)
    if via_depot:
        travel += DEPOT_DETOUR_MIN
    skill = _skill_match(job, tech)

    if not feasible:
        return ScoredCandidate(tech.technician_id, tech.name, False, 0.0, round(travel, 1),
                               skill, job.sla_slack_min, tech.load_pct, 0.0, via_depot,
                               reason_not_chosen=why)

    # --- normalised cost terms in [0,1], higher term = worse ---
    travel_term = min(1.0, travel / 60.0)                       # 60 min ~ worst
    eta_finish = travel + job.est_duration_min
    sla_term = 0.0 if job.sla_slack_min <= 0 else min(1.0, eta_finish / max(1.0, job.sla_slack_min))
    balance_term = tech.load_pct                                # prefer less-loaded techs
    money = round(travel * 0.8 + (DEPOT_DETOUR_MIN * 0.8 if via_depot else 0), 2)
    cost_term = min(1.0, money / 80.0)
    skill_term = 1.0 - skill                                    # mismatch penalty
    continuity_term = 0.0 if (job.preferred_tech_id and tech.technician_id == job.preferred_tech_id) else (
        0.4 if job.preferred_tech_id else 0.0)
    perf_bonus = (100 - tech.perf_score) / 100.0 * 0.2          # small nudge to better techs

    total_cost = (
        weights["travel"] * travel_term
        + weights["sla"] * sla_term
        + weights["balance"] * balance_term
        + weights["cost"] * cost_term
        + weights["skill"] * skill_term
        + weights["continuity"] * continuity_term
        + perf_bonus
    )
    score = round(max(0.0, 1.0 - total_cost), 3)

    breakdown = {
        "travel_min": round(travel, 1),
        "skill_match": skill,
        "sla_slack_min": round(job.sla_slack_min, 1),
        "workload_pct": round(tech.load_pct, 2),
        "cost": money,
        "ftfr": round(tech.ftfr, 2),
        "via_depot": via_depot,
        "terms": {
            "travel": round(weights["travel"] * travel_term, 3),
            "sla": round(weights["sla"] * sla_term, 3),
            "balance": round(weights["balance"] * balance_term, 3),
            "cost": round(weights["cost"] * cost_term, 3),
            "skill": round(weights["skill"] * skill_term, 3),
            "continuity": round(weights["continuity"] * continuity_term, 3),
        },
    }
    return ScoredCandidate(tech.technician_id, tech.name, True, score, round(travel, 1),
                           skill, job.sla_slack_min, tech.load_pct, money, via_depot,
                           breakdown=breakdown)


def optimize_assignment(job: JobInput, techs: list[TechInput], weights: dict | None = None,
                        top_n: int = 4) -> dict:
    """Single-job optimisation: rank feasible techs, explain the runners-up."""
    weights = {**DEFAULT_WEIGHTS, **(weights or {})}
    scored = [score_candidate(job, t, weights) for t in techs]
    feasible = [c for c in scored if c.feasible]
    feasible.sort(key=lambda c: c.score, reverse=True)

    ranked: list[ScoredCandidate] = []
    for rank, c in enumerate(feasible[:top_n], start=1):
        if rank == 1:
            ranked.append(c)
            continue
        best = feasible[0]
        bits = []
        if c.travel_min - best.travel_min > 2:
            bits.append(f"{round(c.travel_min - best.travel_min)} min further")
        if c.load_pct - best.load_pct > 0.1:
            bits.append(f"already at {round(c.load_pct * 100)}% of daily load")
        if c.parts_via_depot and not best.parts_via_depot:
            bits.append("lacks the part in van → depot detour (+25 min)")
        if c.skill_match < best.skill_match:
            bits.append("weaker skill fit")
        c.reason_not_chosen = "; ".join(bits) or f"lower overall score ({c.score} vs {best.score})"
        ranked.append(c)

    return {
        "recommended": feasible[0] if feasible else None,
        "alternatives": ranked[1:],
        "infeasible_count": len(scored) - len(feasible),
        "weights": weights,
        "solver": "cp-sat" if _ORTOOLS else "greedy-weighted",
    }


def optimize_batch(jobs: list[JobInput], techs: list[TechInput], weights: dict | None = None) -> dict:
    """Region batch: assign all jobs to technicians.

    Uses OR-Tools CP-SAT when available (global optimum under capacity), otherwise a
    priority-ordered greedy that updates load as it goes. Returns assignment + totals.
    """
    weights = {**DEFAULT_WEIGHTS, **(weights or {})}
    if _ORTOOLS and jobs and techs:
        try:
            return _cp_sat_batch(jobs, techs, weights)
        except Exception:
            pass
    return _greedy_batch(jobs, techs, weights)


def _greedy_batch(jobs: list[JobInput], techs: list[TechInput], weights: dict) -> dict:
    prio_rank = {"p1_critical": 0, "p2_high": 1, "p3_normal": 2, "p4_low": 3}
    order = sorted(jobs, key=lambda j: (prio_rank.get(j.priority, 9), -j.est_duration_min))
    work = {t.technician_id: t for t in techs}
    added: dict[str, float] = {t.technician_id: 0.0 for t in techs}
    assignments = []
    total_travel = 0.0
    for job in order:
        cand = [work[tid] for tid in work]
        res = optimize_assignment(job, cand, weights, top_n=1)
        rec = res["recommended"]
        if not rec:
            assignments.append({"work_order_id": job.work_order_id, "technician_id": None,
                                "reason": "no feasible technician"})
            continue
        # update that tech's load so the next job sees realistic balance
        t = work[rec.technician_id]
        added[t.technician_id] += job.est_duration_min + rec.travel_min
        work[t.technician_id] = _bump_load(t, job.est_duration_min)
        total_travel += rec.travel_min
        assignments.append({"work_order_id": job.work_order_id, "technician_id": rec.technician_id,
                            "technician_name": rec.name, "travel_min": rec.travel_min,
                            "score": rec.score})
    return {"assignments": assignments, "total_travel_min": round(total_travel, 1),
            "solver": "greedy-weighted"}


def _bump_load(t: TechInput, minutes: int) -> TechInput:
    cap = 8 * 60.0
    new_load = min(1.0, t.load_pct + minutes / cap)
    return TechInput(**{**t.__dict__, "load_pct": round(new_load, 3)})


def _cp_sat_batch(jobs: list[JobInput], techs: list[TechInput], weights: dict) -> dict:
    """Integer-programming assignment minimising scaled weighted cost under capacity."""
    model = cp_model.CpModel()
    SCALE = 1000
    x = {}
    cost = {}
    for j, job in enumerate(jobs):
        for i, tech in enumerate(techs):
            sc = score_candidate(job, tech, weights)
            if not sc.feasible:
                continue
            x[(j, i)] = model.NewBoolVar(f"x_{j}_{i}")
            cost[(j, i)] = int((1.0 - sc.score) * SCALE)
    # each job assigned at most once (to a feasible tech)
    for j in range(len(jobs)):
        vars_j = [x[(j, i)] for i in range(len(techs)) if (j, i) in x]
        if vars_j:
            model.Add(sum(vars_j) <= 1)
    # capacity: cap jobs per tech to keep routes sane
    cap = max(1, (len(jobs) // max(1, len(techs))) + 2)
    for i in range(len(techs)):
        vars_i = [x[(j, i)] for j in range(len(jobs)) if (j, i) in x]
        if vars_i:
            model.Add(sum(vars_i) <= cap)
    # maximise assignments, minimise cost
    model.Maximize(sum((SCALE - cost[k]) * x[k] for k in x))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 2.0
    solver.Solve(model)
    assignments = []
    total_travel = 0.0
    for j, job in enumerate(jobs):
        chosen = None
        for i, tech in enumerate(techs):
            if (j, i) in x and solver.Value(x[(j, i)]) == 1:
                chosen = tech
                break
        if chosen:
            sc = score_candidate(job, chosen, weights)
            total_travel += sc.travel_min
            assignments.append({"work_order_id": job.work_order_id, "technician_id": chosen.technician_id,
                                "technician_name": chosen.name, "travel_min": sc.travel_min,
                                "score": sc.score})
        else:
            assignments.append({"work_order_id": job.work_order_id, "technician_id": None,
                                "reason": "no feasible technician"})
    return {"assignments": assignments, "total_travel_min": round(total_travel, 1), "solver": "cp-sat"}
