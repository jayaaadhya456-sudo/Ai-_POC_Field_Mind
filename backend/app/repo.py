"""Repository helpers: ORM rows -> the plain dicts the optimizer consumes.

Keeps the optimizer pure (no SQLAlchemy imports inside `app/optimizer`). The API
and workers call these to assemble candidate technicians and work-order dicts.
"""
from __future__ import annotations

import uuid
from collections.abc import Callable
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import models

# skill code -> category (mirrors docs/03 §3 taxonomy)
SKILL_CATEGORY: dict[str, str] = {
    "FTTH_CERTIFIED": "fiber", "GPON": "fiber", "OTDR": "fiber", "FIBER_SPLICING": "fiber",
    "MPLS": "enterprise", "SDWAN": "enterprise", "BGP": "enterprise",
    "ENTERPRISE_ROUTING": "enterprise", "SWITCHING": "enterprise",
    "MICROWAVE": "tower", "TOWER_RF": "tower", "LTE_4G": "tower", "NR_5G": "tower",
    "DWDM": "core", "CORE_TRANSPORT": "core", "NOC_OPS": "core",
    "POWER_SYSTEMS": "power", "BATTERY_DC": "power",
    "INSTALL_RESIDENTIAL": "general", "CPE_CONFIG": "general",
}

ACTIVE_STATES = ("proposed", "notified", "accepted", "en_route", "on_site")


def job_category_for(required_skills: list[str]) -> str:
    for code in required_skills:
        if code in SKILL_CATEGORY:
            return SKILL_CATEGORY[code]
    return "general"


def _current_load(db: Session, technician_id: uuid.UUID) -> int:
    stmt = select(func.count()).select_from(models.Assignment).where(
        models.Assignment.technician_id == technician_id,
        models.Assignment.state.in_(ACTIVE_STATES),
    )
    return int(db.execute(stmt).scalar_one())


def build_tech_dict(db: Session, tech: models.Technician) -> dict:
    skills = db.execute(
        select(models.Skill.code, models.TechnicianSkill.certified, models.TechnicianSkill.proficiency)
        .join(models.TechnicianSkill, models.TechnicianSkill.skill_id == models.Skill.id)
        .where(models.TechnicianSkill.technician_id == tech.id)
    ).all()
    certified = {code for code, cert, _ in skills if cert}
    proficiency = {code: int(prof) for code, _, prof in skills}

    parts = db.execute(
        select(models.PartsCatalog.code)
        .join(models.VanInventory, models.VanInventory.part_id == models.PartsCatalog.id)
        .where(models.VanInventory.technician_id == tech.id, models.VanInventory.qty > 0)
    ).all()
    van_parts = {code for (code,) in parts}

    return {
        "id": str(tech.id),
        "name": tech.name,
        "zone": tech.zone,
        "active": tech.active,
        "shift_start": tech.shift_start,
        "shift_end": tech.shift_end,
        "home_lat": tech.home_lat,
        "home_lng": tech.home_lng,
        "cur_lat": tech.cur_lat,
        "cur_lng": tech.cur_lng,
        "ftf_rate": float(tech.ftf_rate),
        "tech_ftf": {k: float(v) for k, v in (tech.tech_ftf or {}).items()},
        "certified_skills": certified,
        "proficiency": proficiency,
        "van_parts": van_parts,
        "current_load": _current_load(db, tech.id),
    }


def load_candidate_techs(db: Session, zone: str | None = None) -> list[dict]:
    stmt = select(models.Technician).where(models.Technician.active.is_(True))
    if zone:
        stmt = stmt.where(models.Technician.zone == zone)
    techs = db.execute(stmt).scalars().all()
    return [build_tech_dict(db, t) for t in techs]


def build_wo_dict(db: Session, wo: models.WorkOrder) -> dict:
    site = db.get(models.Site, wo.site_id)
    customer = db.get(models.Customer, site.customer_id) if site else None
    u = wo.understanding or {}
    required = [s["code"] for s in u.get("required_skills", [])]
    parts = [p["code"] for p in u.get("spare_parts", [])]
    priority = (u.get("priority") or {}).get("value", "P3")
    est = (u.get("est_duration_min") or {}).get("value", 90)
    restore_mins = (u.get("sla_target") or {}).get("restore_mins", 1440)
    created = wo.created_at or datetime.now(timezone.utc)
    return {
        "id": str(wo.id),
        "zone": site.zone if site else None,
        "site_lat": site.lat if site else 0.0,
        "site_lng": site.lng if site else 0.0,
        "required_skills": required,
        "spare_parts": parts,
        "customer_tier": customer.tier if customer else "standard",
        "priority": priority,
        "est_duration_min": est,
        "restore_deadline": created + timedelta(minutes=restore_mins),
        "job_category": job_category_for(required),
    }


def sla_lookup_factory(db: Session) -> Callable[[str, str], tuple[int, int]]:
    rows = db.execute(select(models.SLAPolicy)).scalars().all()
    table = {(r.customer_tier, r.priority): (r.response_mins, r.restore_mins) for r in rows}

    def _lookup(tier: str, priority: str) -> tuple[int, int]:
        if (tier, priority) in table:
            return table[(tier, priority)]
        # sensible defaults if a (tier, priority) pair wasn't seeded
        defaults = {"P1": (240, 1440), "P2": (480, 2160), "P3": (1440, 4320), "P4": (2880, 8640)}
        return defaults.get(priority, (1440, 4320))

    return _lookup


def build_understanding_ctx(db: Session, wo: models.WorkOrder) -> dict:
    site = db.get(models.Site, wo.site_id)
    customer = db.get(models.Customer, site.customer_id) if site else None
    repeat = _repeat_fault(db, wo)
    return {
        "customer_tier": customer.tier if customer else "standard",
        "zone": site.zone if site else None,
        "downstream_customers": site.downstream_customers if site else 1,
        "is_backhaul": site.is_backhaul if site else False,
        "has_location": bool(site and site.lat),
        "has_certified_tech_in_zone": True,
        "has_part_in_zone": True,
        "repeat_fault": repeat,
    }


def _repeat_fault(db: Session, wo: models.WorkOrder) -> bool:
    """True if this site had another work order in the prior 30 days."""
    since = (wo.created_at or datetime.now(timezone.utc)) - timedelta(days=30)
    stmt = select(func.count()).select_from(models.WorkOrder).where(
        models.WorkOrder.site_id == wo.site_id,
        models.WorkOrder.id != wo.id,
        models.WorkOrder.created_at >= since,
    )
    return int(db.execute(stmt).scalar_one()) > 0
