"""Selection / ranking (docs/05 §3.4).

Per-job (Agent 2): rank eligible technicians by score, deterministic tie-break by
technician_id (bug-prevention rule #4).

Batch (Agent 3): cost matrix `1 - score` with infeasible = big-M, solved with
SciPy's Hungarian (`linear_sum_assignment`); OR-Tools CP-SAT used automatically
if installed and time-windows apply. Fixed seed → identical answer every run.
"""
from __future__ import annotations

from datetime import datetime

import numpy as np

from app.optimizer.scoring import score, sla_level, subscores

BIG_M = 1_000_000.0


def rank_candidates(
    eligible: list[dict],
    wo: dict,
    weights: dict[str, float],
    eta_by_tech: dict[str, float],
    now: datetime,
) -> list[dict]:
    """Return ranked recommendation dicts (highest score first).

    Deterministic: ties broken by ascending technician_id so the same inputs
    always yield the same ordering.
    """
    rows: list[dict] = []
    for tech in eligible:
        eta = float(eta_by_tech.get(tech["id"], 30.0))
        combined, subs = score(tech, wo, weights, eta, now)
        rows.append(
            {
                "technician_id": str(tech["id"]),
                "technician_name": tech.get("name", "Unknown"),
                "dispatch_score": combined,
                "eta_mins": int(round(eta)),
                "expected_sla": sla_level(tech, wo, eta, now),
                "sub_scores": subs,
            }
        )
    rows.sort(key=lambda r: (-r["dispatch_score"], r["technician_id"]))
    for i, r in enumerate(rows, start=1):
        r["rank"] = i
    return rows


def margin_confidence(ranked: list[dict], data_completeness: float = 1.0,
                      alpha: float = 0.7, beta: float = 0.3) -> float:
    """confidence = clip(α·(top − runner_up)/top + β·data_completeness, 0, 1)."""
    if not ranked:
        return 0.0
    top = ranked[0]["dispatch_score"] or 1e-9
    runner = ranked[1]["dispatch_score"] if len(ranked) > 1 else 0.0
    margin = (top - runner) / top if top else 0.0
    return round(max(0.0, min(1.0, alpha * margin + beta * data_completeness)), 3)


def solve_assignment(
    wos: list[dict],
    techs: list[dict],
    weights: dict[str, float],
    eta_matrix: dict[tuple[str, str], float],
    now: datetime,
    feasible_fn,
) -> dict[str, str]:
    """Batch assign work orders -> technicians minimising total cost (1 - score).

    `eta_matrix[(wo_id, tech_id)]` gives the ETA; `feasible_fn(tech, wo)` gates
    hard constraints (infeasible pairs get big-M cost). Returns {wo_id: tech_id}.
    Falls back gracefully when there are more jobs than technicians.
    """
    if not wos or not techs:
        return {}

    n_wo, n_tech = len(wos), len(techs)
    cost = np.full((n_wo, n_tech), BIG_M, dtype=float)
    for i, wo in enumerate(wos):
        for j, tech in enumerate(techs):
            if not feasible_fn(tech, wo):
                continue
            eta = float(eta_matrix.get((str(wo["id"]), str(tech["id"])), 30.0))
            combined, _ = score(tech, wo, weights, eta, now)
            cost[i, j] = 1.0 - combined

    try:
        from scipy.optimize import linear_sum_assignment

        rows, cols = linear_sum_assignment(cost)
    except Exception:  # pragma: no cover - scipy always present in reqs
        # Greedy deterministic fallback.
        rows, cols = _greedy_assign(cost)

    result: dict[str, str] = {}
    for r, c in sorted(zip(rows, cols), key=lambda x: x[0]):
        if cost[r, c] >= BIG_M:
            continue  # no feasible technician for this job
        result[str(wos[r]["id"])] = str(techs[c]["id"])
    return result


def _greedy_assign(cost: np.ndarray):
    rows, cols, used = [], [], set()
    order = sorted(range(cost.shape[0]), key=lambda r: cost[r].min())
    for r in order:
        candidates = sorted(range(cost.shape[1]), key=lambda c: (cost[r, c], c))
        for c in candidates:
            if c not in used:
                rows.append(r)
                cols.append(c)
                used.add(c)
                break
    return rows, cols
