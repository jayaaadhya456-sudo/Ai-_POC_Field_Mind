"""Hard-constraint feasibility filter (bug-prevention rule #3).

Pure functions: dict in, boolean out. No DB, no LLM, no network. A technician is
*eliminated*, not down-scored, if any hard constraint fails — you cannot
out-score a missing fiber certification (canonical decision #4).

Technician dict shape (built by the dispatch agent / factories):
    {
      "id": str, "name": str, "zone": str, "active": bool,
      "shift_start": datetime.time, "shift_end": datetime.time,
      "certified_skills": set[str],          # codes the tech holds *and* is certified in
      "van_parts": set[str],                 # part codes currently on the van
      ...
    }

Work-order dict shape:
    {
      "id": str, "zone": str,
      "required_skills": list[str],          # codes that must all be held
      "spare_parts": list[str],              # recommended part codes (primary first)
      ...
    }
"""
from __future__ import annotations

from datetime import datetime, time


def _on_shift(tech: dict, now: datetime) -> bool:
    start: time | None = tech.get("shift_start")
    end: time | None = tech.get("shift_end")
    if start is None or end is None:
        return True
    t = now.timetz().replace(tzinfo=None)
    if start <= end:
        return start <= t <= end
    # overnight shift wraps midnight
    return t >= start or t <= end


def feasibility_reasons(tech: dict, wo: dict, now: datetime) -> dict[str, bool]:
    """Per-constraint pass/fail map — drives the 'why ineligible' explanation."""
    required = set(wo.get("required_skills") or [])
    held = set(tech.get("certified_skills") or [])
    parts = wo.get("spare_parts") or []
    van = set(tech.get("van_parts") or [])
    # POC: require only the *primary* recommended part on the van; the rest are
    # collectable. No recommended parts -> the parts constraint is vacuously true.
    primary_part_ok = (not parts) or (parts[0] in van)
    return {
        "active": bool(tech.get("active", True)),
        "has_skills": required.issubset(held),
        "in_zone": tech.get("zone") == wo.get("zone"),
        "on_shift": _on_shift(tech, now),
        "has_primary_part": primary_part_ok,
    }


def is_feasible(tech: dict, wo: dict, now: datetime) -> bool:
    return all(feasibility_reasons(tech, wo, now).values())


def filter_feasible(techs: list[dict], wo: dict, now: datetime) -> list[dict]:
    """Eligible technicians only. Empty list is a valid, expected result
    (the caller surfaces `infeasible_reason` — never index [0] blindly)."""
    return [t for t in techs if is_feasible(t, wo, now)]


def infeasible_reason(techs: list[dict], wo: dict, now: datetime) -> str:
    """Human-readable explanation of why zero technicians are eligible."""
    if not techs:
        return "No technicians in the roster."
    # Tally the most common failing constraint to point the dispatcher at it.
    tally: dict[str, int] = {}
    for t in techs:
        for k, ok in feasibility_reasons(t, wo, now).items():
            if not ok:
                tally[k] = tally.get(k, 0) + 1
    if not tally:
        return "No eligible technician (unknown constraint)."
    worst = max(tally, key=lambda k: tally[k])
    labels = {
        "active": "all candidates are marked inactive",
        "has_skills": f"no technician holds the required skills {wo.get('required_skills')}",
        "in_zone": f"no technician is in zone {wo.get('zone')}",
        "on_shift": "no technician is on shift",
        "has_primary_part": f"no technician carries part {(wo.get('spare_parts') or ['?'])[0]}",
    }
    return f"No eligible technician — {labels.get(worst, worst)}. Relax this constraint."
