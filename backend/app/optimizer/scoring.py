"""Soft-objective scoring + weight profiles (docs/05 §3.2-3.3).

Every objective is normalised to [0,1] (1 = best) and combined with the active
profile. Weight profiles **must sum to 1.0** — asserted at import (bug-prevention
rule #10). Pure functions, no I/O, deterministic.
"""
from __future__ import annotations

from datetime import datetime

# --- Network criticality (Hospital > Bank > Gov > Enterprise > Premium > Residential)
DEFAULT_CRITICALITY: dict[str, float] = {
    "healthcare": 1.00,
    "emergency": 1.00,
    "banking": 0.85,
    "government": 0.75,
    "enterprise": 0.65,
    "premium": 0.55,
    "standard": 0.40,
    "residential": 0.40,
}

# --- Normalisation constants ------------------------------------------------
ETA_MAX_MIN = 120.0     # an ETA at/above this scores 0 on travel
SLACK_MAX_MIN = 240.0   # SLA slack at/above this scores 1 on sla_risk_margin
LOAD_CAP = 8            # jobs per technician per day (workload denominator)

# --- Weight profiles --------------------------------------------------------
DEFAULT_WEIGHTS: dict[str, float] = {
    "travel_eta": 0.28,
    "sla_risk_margin": 0.24,
    "network_criticality": 0.16,
    "workload_balance": 0.14,
    "performance_tech_ftf": 0.13,
    "skill_proficiency": 0.05,
}
# NOTE: the other four objectives sum to 0.48, so travel_eta + sla_risk_margin
# must equal 0.52 for a profile to sum to 1.0. (The source docs' illustrative
# numbers summed to 1.04 / 1.10 — caught by `_validate` below, which is the
# point of bug-prevention rule #10.)
SLA_FIRST: dict[str, float] = {**DEFAULT_WEIGHTS, "sla_risk_margin": 0.40, "travel_eta": 0.12}
TRAVEL_FIRST: dict[str, float] = {**DEFAULT_WEIGHTS, "travel_eta": 0.40, "sla_risk_margin": 0.12}

PROFILES: dict[str, dict[str, float]] = {
    "default": DEFAULT_WEIGHTS,
    "sla_first": SLA_FIRST,
    "travel_first": TRAVEL_FIRST,
}


def _validate(profiles: dict[str, dict[str, float]]) -> None:
    for name, w in profiles.items():
        total = round(sum(w.values()), 6)
        if total != 1.0:
            raise ValueError(
                f"Weight profile '{name}' must sum to 1.0, got {total}. "
                "Fix the profile (bug-prevention rule #10)."
            )


# Guard runs at import — a bad profile refuses to load the module.
_validate(PROFILES)


def _clip(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def job_category(wo: dict) -> str | None:
    return wo.get("job_category")


def subscores(tech: dict, wo: dict, eta_mins: float, now: datetime) -> dict[str, float]:
    """Compute the six normalised objectives for one (tech, wo) pair."""
    # travel / ETA
    travel = _clip(1.0 - (eta_mins / ETA_MAX_MIN))

    # SLA-risk margin: slack = deadline - (now + eta + est_duration)
    deadline: datetime | None = wo.get("restore_deadline")
    est_dur = float(wo.get("est_duration_min") or 60)
    if deadline is not None:
        slack = (deadline - now).total_seconds() / 60.0 - (eta_mins + est_dur)
    else:
        slack = SLACK_MAX_MIN  # no deadline known -> treat as safe
    sla_margin = _clip(slack / SLACK_MAX_MIN)

    # network criticality
    tier = wo.get("customer_tier", "standard")
    crit = wo.get("criticality_weights", DEFAULT_CRITICALITY).get(tier, 0.40)

    # workload balance
    load = float(tech.get("current_load", 0))
    workload = _clip(1.0 - (load / LOAD_CAP))

    # performance: technology-specific FTF, fall back to general ftf_rate
    cat = job_category(wo)
    tech_ftf = tech.get("tech_ftf") or {}
    if cat and cat in tech_ftf:
        perf = float(tech_ftf[cat])
    else:
        perf = float(tech.get("ftf_rate", 0.80))

    # skill proficiency: mean proficiency over required skills / 5
    required = wo.get("required_skills") or []
    prof_map = tech.get("proficiency") or {}
    if required:
        provs = [float(prof_map.get(code, 3)) for code in required]
        proficiency = _clip(sum(provs) / len(provs) / 5.0)
    else:
        proficiency = 0.6

    return {
        "travel_eta": round(travel, 4),
        "sla_risk_margin": round(sla_margin, 4),
        "network_criticality": round(float(crit), 4),
        "workload_balance": round(workload, 4),
        "performance_tech_ftf": round(perf, 4),
        "skill_proficiency": round(proficiency, 4),
    }


def score(tech: dict, wo: dict, weights: dict[str, float], eta_mins: float, now: datetime):
    """Return (combined_score rounded to 4dp, subscore_dict)."""
    s = subscores(tech, wo, eta_mins, now)
    combined = round(sum(weights[k] * s[k] for k in weights), 4)
    return combined, s


def sla_level(tech: dict, wo: dict, eta_mins: float, now: datetime) -> str:
    """SAFE / AT_RISK / BREACH from the time budget (POC = rule, prod = model)."""
    deadline: datetime | None = wo.get("restore_deadline")
    if deadline is None:
        return "met"
    est_dur = float(wo.get("est_duration_min") or 60)
    slack = (deadline - now).total_seconds() / 60.0 - (eta_mins + est_dur)
    if slack > 60:
        return "met"
    if slack >= 0:
        return "at_risk"
    return "breach"
