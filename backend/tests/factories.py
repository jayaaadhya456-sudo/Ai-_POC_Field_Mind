"""Test factories.

Pure-dict factories build optimizer-shaped technicians/work orders with no DB —
used by the unit + bug-guard layers. The fixed_demo_* helpers feed the
determinism guard.
"""
from __future__ import annotations

from datetime import datetime, time, timedelta, timezone

NOW = datetime(2026, 6, 24, 10, 0, tzinfo=timezone.utc)


def make_tech_dict(
    tid: str,
    name: str = "Tech",
    zone: str = "DE-MUC-01",
    skills: set[str] | None = None,
    parts: set[str] | None = None,
    *,
    lat: float = 48.137,
    lng: float = 11.575,
    ftf_rate: float = 0.80,
    tech_ftf: dict | None = None,
    load: int = 0,
    active: bool = True,
    proficiency: dict | None = None,
) -> dict:
    skills = skills if skills is not None else {"FTTH_CERTIFIED", "OTDR"}
    return {
        "id": tid,
        "name": name,
        "zone": zone,
        "active": active,
        "shift_start": time(6, 0),
        "shift_end": time(22, 0),
        "home_lat": lat,
        "home_lng": lng,
        "cur_lat": None,
        "cur_lng": None,
        "ftf_rate": ftf_rate,
        "tech_ftf": tech_ftf or {"fiber": 0.92},
        "certified_skills": skills,
        "proficiency": proficiency or {c: 4 for c in skills},
        "van_parts": parts if parts is not None else {"FPC-SC-2M", "ONT-XG-440"},
        "current_load": load,
    }


def make_wo_dict(
    wid: str = "wo-1",
    zone: str = "DE-MUC-01",
    *,
    required_skills: list[str] | None = None,
    spare_parts: list[str] | None = None,
    tier: str = "banking",
    priority: str = "P1",
    restore_mins: int = 240,
    est_duration_min: int = 105,
    lat: float = 48.140,
    lng: float = 11.578,
    now: datetime = NOW,
) -> dict:
    return {
        "id": wid,
        "zone": zone,
        "site_lat": lat,
        "site_lng": lng,
        "required_skills": required_skills if required_skills is not None else ["FTTH_CERTIFIED", "OTDR"],
        "spare_parts": spare_parts if spare_parts is not None else ["FPC-SC-2M"],
        "customer_tier": tier,
        "priority": priority,
        "est_duration_min": est_duration_min,
        "restore_deadline": now + timedelta(minutes=restore_mins),
        "job_category": "fiber",
    }


def fixed_demo_wo() -> dict:
    return make_wo_dict("demo-wo")


def fixed_demo_techs() -> list[dict]:
    return [
        make_tech_dict("t-1", "Raj K.", lat=48.139, lng=11.576, ftf_rate=0.95, tech_ftf={"fiber": 0.95}),
        make_tech_dict("t-2", "Mara L.", lat=48.150, lng=11.590, ftf_rate=0.82, tech_ftf={"fiber": 0.86}),
        make_tech_dict("t-3", "Otto P.", lat=48.130, lng=11.560, ftf_rate=0.88, tech_ftf={"fiber": 0.90}),
        # ineligible: wrong skills
        make_tech_dict("t-4", "Sven Q.", skills={"MPLS"}, parts={"SFP-10G-LR"}, tech_ftf={"enterprise": 0.9}),
        # ineligible: wrong zone
        make_tech_dict("t-5", "Lena R.", zone="FR-PAR-04"),
    ]
