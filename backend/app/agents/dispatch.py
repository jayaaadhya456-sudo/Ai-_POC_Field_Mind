"""Agent 2 — Intelligent Dispatch (docs/05 §7, §3).

Topology: load_candidates -> feasibility_filter -> maps_eta -> score -> select ->
llm_explain. The LLM only narrates; the solver decides. Pure function over dicts
(`run_dispatch`) so it's deterministic and unit-testable; the API wires the DB.
"""
from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone

from app.optimizer.constraints import filter_feasible, infeasible_reason
from app.optimizer.scoring import PROFILES
from app.optimizer.solve import margin_confidence, rank_candidates
from app.services.llm import _stub_explain
from app.services.maps import haversine_eta


def _tech_pos(t: dict) -> tuple[float, float]:
    lat = t.get("cur_lat") if t.get("cur_lat") is not None else t.get("home_lat")
    lng = t.get("cur_lng") if t.get("cur_lng") is not None else t.get("home_lng")
    return float(lat), float(lng)


def _data_completeness(wo: dict) -> float:
    needed = ["required_skills", "site_lat", "site_lng", "customer_tier", "priority"]
    present = sum(1 for k in needed if wo.get(k) not in (None, [], ""))
    return present / len(needed)


def run_dispatch(
    wo: dict,
    techs: list[dict],
    weight_profile: str = "default",
    eta_fn: Callable[..., float] = haversine_eta,
    explain_fn: Callable[[dict], str] | None = None,
    now: datetime | None = None,
) -> dict:
    """Return a DispatchRecommendation-shaped dict (contract 7.2)."""
    now = now or datetime.now(timezone.utc)
    weights = PROFILES.get(weight_profile, PROFILES["default"])
    candidate_count = len(techs)

    eligible = filter_feasible(techs, wo, now)
    if not eligible:
        return {
            "work_order_id": str(wo["id"]),
            "weight_profile": weight_profile,
            "eligible_count": 0,
            "candidate_count": candidate_count,
            "recommendations": [],
            "confidence": 0.0,
            "infeasible_reason": infeasible_reason(techs, wo, now),
        }

    wlat, wlng = float(wo["site_lat"]), float(wo["site_lng"])
    eta_by_tech: dict[str, float] = {}
    for t in eligible:
        tlat, tlng = _tech_pos(t)
        eta_by_tech[t["id"]] = eta_fn(tlat, tlng, wlat, wlng)

    ranked = rank_candidates(eligible, wo, weights, eta_by_tech, now)

    explain = explain_fn or _stub_explain
    for r in ranked:
        facts = {
            "technician_name": r["technician_name"],
            "sub_scores": r["sub_scores"],
            "eta_mins": r["eta_mins"],
            "job_category": wo.get("job_category", "the job"),
        }
        if r["rank"] == 1:
            r["reason"] = explain(facts)
        else:
            r["reason"] = (
                f"Eligible alternative — score {r['dispatch_score']:.2f}, "
                f"ETA {r['eta_mins']} min, SLA {r['expected_sla']}."
            )

    confidence = margin_confidence(ranked, data_completeness=_data_completeness(wo))

    return {
        "work_order_id": str(wo["id"]),
        "weight_profile": weight_profile,
        "eligible_count": len(eligible),
        "candidate_count": candidate_count,
        "recommendations": ranked,
        "confidence": confidence,
        "infeasible_reason": None,
    }
