"""Agent 3 — Dynamic Rescheduling (docs/05 §3.5, §7).

Re-runs the affected slice under three weight profiles (SLA-first, travel-first,
balanced), dedupes identical solutions, and returns 2-3 labelled trade-offs. Same
deterministic engine as Agent 2 — different trigger and weights, not a second
scoring system (canonical decision: Agents 2 & 3 are one engine).
"""
from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone

from app.optimizer.constraints import is_feasible
from app.optimizer.scoring import PROFILES, score, sla_level
from app.optimizer.solve import solve_assignment
from app.services.maps import haversine_eta

# (profile_key, label) in presentation order; SLA-first is the recommended default.
_PROFILE_PLAN = [
    ("sla_first", "Minimize SLA risk"),
    ("travel_first", "Minimize travel"),
    ("default", "Balanced"),
]


def _tech_pos(t: dict) -> tuple[float, float]:
    lat = t.get("cur_lat") if t.get("cur_lat") is not None else t.get("home_lat")
    lng = t.get("cur_lng") if t.get("cur_lng") is not None else t.get("home_lng")
    return float(lat), float(lng)


def _build_eta_matrix(wos: list[dict], techs: list[dict], eta_fn) -> dict[tuple[str, str], float]:
    m: dict[tuple[str, str], float] = {}
    for wo in wos:
        wlat, wlng = float(wo["site_lat"]), float(wo["site_lng"])
        for t in techs:
            tlat, tlng = _tech_pos(t)
            m[(str(wo["id"]), str(t["id"]))] = eta_fn(tlat, tlng, wlat, wlng)
    return m


def _plan_metrics(plan: dict[str, str], wos: list[dict], techs: list[dict],
                  eta_matrix, weights, now) -> dict:
    techs_by_id = {str(t["id"]): t for t in techs}
    wos_by_id = {str(w["id"]): w for w in wos}
    total_travel = 0.0
    n_met = n_at_risk = n_breach = 0
    for wo_id, tech_id in plan.items():
        eta = eta_matrix.get((wo_id, tech_id), 30.0)
        total_travel += eta
        lvl = sla_level(techs_by_id[tech_id], wos_by_id[wo_id], eta, now)
        n_met += lvl == "met"
        n_at_risk += lvl == "at_risk"
        n_breach += lvl == "breach"
    return {
        "total_travel": round(total_travel, 1),
        "n_met": n_met,
        "n_at_risk": n_at_risk,
        "n_breach": n_breach,
        "assignments_changed": len(plan),
    }


def _option_reason(label: str, m: dict, travel_saved: int) -> str:
    if "SLA" in label:
        return (
            f"Re-routes to the qualified technician that protects the deadline: "
            f"{m['n_met']} on-time, {m['n_at_risk']} at-risk across {m['assignments_changed']} job(s)."
        )
    if "travel" in label.lower():
        return (
            f"Minimises driving — saves ~{travel_saved} min of travel across "
            f"{m['assignments_changed']} job(s), with {m['n_at_risk']} at-risk."
        )
    return (
        f"Balances travel and SLA: {m['n_met']} on-time, {m['n_at_risk']} at-risk, "
        f"~{travel_saved} min travel saved."
    )


def run_reschedule(
    affected_wos: list[dict],
    techs: list[dict],
    eta_fn: Callable[..., float] = haversine_eta,
    explain_fn: Callable[[dict], str] | None = None,
    now: datetime | None = None,
) -> dict:
    """Return {'options': [...]} per contract 7.3 — 2-3 distinct trade-offs."""
    now = now or datetime.now(timezone.utc)
    if not affected_wos or not techs:
        return {"options": []}

    eta_matrix = _build_eta_matrix(affected_wos, techs, eta_fn)
    feasible_fn = lambda t, w: is_feasible(t, w, now)  # noqa: E731

    raw_plans = []
    for key, label in _PROFILE_PLAN:
        weights = PROFILES[key]
        plan = solve_assignment(affected_wos, techs, weights, eta_matrix, now, feasible_fn)
        metrics = _plan_metrics(plan, affected_wos, techs, eta_matrix, weights, now)
        raw_plans.append((label, plan, metrics))

    # Dedupe identical solutions (same wo->tech mapping); keep first occurrence.
    seen: set = set()
    unique = []
    for label, plan, metrics in raw_plans:
        sig = tuple(sorted(plan.items()))
        if sig in seen:
            continue
        seen.add(sig)
        unique.append((label, plan, metrics))

    worst_travel = max((m["total_travel"] for _, _, m in unique), default=0.0)

    options = []
    for i, (label, plan, metrics) in enumerate(unique):
        travel_saved = int(round(worst_travel - metrics["total_travel"]))
        reason = _option_reason(label, metrics, travel_saved)
        if explain_fn:
            try:
                reason = explain_fn(
                    {"label": label, **metrics, "travel_saved_mins": travel_saved}
                ) or reason
            except Exception:
                pass
        # Confidence: fewer breaches + clear trade-off => higher.
        conf = round(max(0.5, min(0.95, 0.9 - 0.15 * metrics["n_breach"] - 0.03 * metrics["n_at_risk"])), 2)
        options.append(
            {
                "index": i,
                "label": label,
                "assignments_changed": metrics["assignments_changed"],
                "travel_saved_mins": travel_saved,
                "sla_improvement": f"{metrics['n_met']} on-time / {metrics['n_at_risk']} at-risk / {metrics['n_breach']} breach",
                "confidence": conf,
                "reason": reason,
            }
        )
    return {"options": options}
