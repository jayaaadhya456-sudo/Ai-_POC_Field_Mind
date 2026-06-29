"""Admin / config APIs (06-API §6) + the demo control plane (reset, scripted disruptions, state)."""
from __future__ import annotations

import json
import random
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import models as m
from ..ai import agent, ml
from ..ai import optimizer as opt
from ..auth import require
from ..config import settings
from ..db import get_session
from ..realtime import hub
from ..schemas import DisruptionRequest, WeightsConfig
from ..services import dispatch
from ..seed import seed_all
from ..verticals import PACKS, get_pack

router = APIRouter(prefix="/api/v1", tags=["admin"])


# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
@router.get("/config/optimization-weights")
def get_weights():
    return opt.DEFAULT_WEIGHTS


@router.put("/config/optimization-weights")
def put_weights(body: WeightsConfig, _=Depends(require("admin:config"))):
    for k, v in body.model_dump(exclude_none=True).items():
        if k in opt.DEFAULT_WEIGHTS:
            opt.DEFAULT_WEIGHTS[k] = v
    return opt.DEFAULT_WEIGHTS


@router.put("/config/sla")
def put_sla(vertical: str, priority: str, response: int, onsite: int, restore: int,
            _=Depends(require("admin:config"))):
    """Editable SLA targets per vertical/priority (FR-12.1)."""
    pack = get_pack(vertical)
    pack.sla[priority] = (response, onsite, restore)
    return {"vertical": vertical, "sla": pack.sla}


@router.get("/config/autonomy-policy")
def get_autonomy():
    return {"policy": dispatch.AUTONOMY_POLICY,
            "confidence_threshold": settings.autonomy_confidence_threshold}


@router.put("/config/autonomy-policy")
def put_autonomy(policy: dict, _=Depends(require("admin:config"))):
    for k, v in policy.items():
        if k in dispatch.AUTONOMY_POLICY:
            dispatch.AUTONOMY_POLICY[k] = v
    return dispatch.AUTONOMY_POLICY


@router.get("/config/vertical-pack")
def vertical_pack(vertical: str | None = None):
    pack = get_pack(vertical or settings.demo_vertical)
    return {
        "key": pack.key, "label": pack.label, "skills": pack.skills,
        "parts": {k: {"name": v[0], "cost": v[1]} for k, v in pack.parts.items()},
        "asset_types": pack.asset_types,
        "issues": [{"category": i.category, "subtype": i.subtype, "skill": i.skill_code,
                    "min_level": i.min_level, "parts": i.parts, "priority": i.base_priority,
                    "required_cert": i.required_cert} for i in pack.issues],
        "sla": pack.sla,
    }


@router.get("/models")
def models():
    from ..ai import rag
    return {"versions": ml.model_versions(), "agent_mode": agent.agent_mode(),
            "solver": "cp-sat" if opt._ORTOOLS else "greedy-weighted",
            "rag": rag.mode(), "auth_enabled": settings.auth_enabled,
            "integrations": {"llm": settings.llm_enabled, "maps": settings.maps_enabled}}


@router.get("/audit")
def audit(limit: int = 50, db: Session = Depends(get_session)):
    events = (db.query(m.DispatchEvent).order_by(m.DispatchEvent.at.desc()).limit(limit).all())
    decisions = (db.query(m.DispatchDecision).order_by(m.DispatchDecision.decided_at.desc())
                 .limit(limit).all())
    return {
        "dispatch_events": [{"id": e.id, "type": e.event_type, "work_order_id": e.work_order_id,
                             "payload": json.loads(e.payload), "impact": json.loads(e.impact),
                             "at": e.at.isoformat()} for e in events],
        "decisions": [{"work_order_id": d.work_order_id, "tech_id": d.final_tech_id,
                       "mode": d.decision_mode, "overridden": d.overridden,
                       "reason": d.override_reason, "by": d.decided_by,
                       "at": d.decided_at.isoformat()} for d in decisions],
    }


# ---------------------------------------------------------------------------
# Demo control plane
# ---------------------------------------------------------------------------
@router.get("/demo/state")
def demo_state(db: Session = Depends(get_session)):
    counts = {
        "technicians": db.query(m.Technician).count(),
        "customers": db.query(m.Customer).count(),
        "open": db.query(m.WorkOrder).filter(m.WorkOrder.status.in_(["new", "triaged"])).count(),
        "assigned": db.query(m.WorkOrder).filter(m.WorkOrder.status == "assigned").count(),
        "in_progress": db.query(m.WorkOrder).filter(
            m.WorkOrder.status.in_(["en_route", "on_site", "in_progress"])).count(),
        "completed": db.query(m.WorkOrder).filter(m.WorkOrder.status.in_(["completed", "closed"])).count(),
    }
    return {
        "vertical": settings.demo_vertical, "city": settings.demo_city,
        "traffic": dispatch.TRAFFIC, "autonomy": dispatch.AUTONOMY_POLICY,
        "agent_mode": agent.agent_mode(),
        "integrations": {"llm": settings.llm_enabled, "maps": settings.maps_enabled},
        "counts": counts,
    }


@router.post("/demo/reset")
def demo_reset(vertical: str | None = None, db: Session = Depends(get_session)):
    dispatch.TRAFFIC["global"] = 1.4
    dispatch.TRAFFIC["zones"] = {}
    summary = seed_all(db, vertical or settings.demo_vertical)
    hub.publish("dispatch:board", "demo.reset", summary)
    return {"ok": True, "reset": summary}


@router.post("/demo/disruption")
def demo_disruption(body: DisruptionRequest, db: Session = Depends(get_session)):
    """Fire a scripted disruption (Scene 7): traffic / sick-leave / emergency / reschedule."""
    rng = random.Random()
    if body.type == "traffic_incident":
        region = body.region or "south"
        dispatch.TRAFFIC["zones"][region] = 1.95
        db.add(m.DispatchEvent(event_type="traffic_delay",
                               payload=json.dumps({"region": region, "factor": 1.95})))
        db.commit()
        hub.publish("alerts:sla", "traffic.incident", {"region": region})
        reopt = dispatch.reoptimize(db, scope="region", region=region, trigger="traffic_incident")
        return {"type": "traffic_incident", "region": region, "reoptimized": reopt}

    if body.type == "sick_leave":
        tech = (db.query(m.Technician).filter_by(active=True)
                .order_by(m.Technician.assigned_minutes_today.desc()).first())
        tech.active = False
        released = []
        for wo in db.query(m.WorkOrder).filter(m.WorkOrder.assigned_tech_id == tech.id,
                                               m.WorkOrder.status.in_(["assigned", "accepted"])).all():
            wo.assigned_tech_id = None
            dispatch._set_status(db, wo, "triaged", "system", reason=f"{tech.name} sick leave")
            released.append(wo.wo_number)
        tech.assigned_minutes_today = 0
        db.add(m.DispatchEvent(event_type="sick_leave",
                               payload=json.dumps({"technician": tech.name, "released": released})))
        db.commit()
        hub.publish("alerts:sla", "tech.sick_leave", {"technician": tech.name, "released": released})
        reopt = dispatch.reoptimize(db, scope="region", trigger="sick_leave")
        return {"type": "sick_leave", "technician": tech.name, "released": released, "reoptimized": reopt}

    if body.type == "emergency":
        pack = get_pack(settings.demo_vertical)
        crit = next((i for i in pack.issues if i.base_priority == "p1_critical"), pack.issues[0])
        raw = body.raw_text or crit.keywords[0]
        cust = (db.query(m.Customer).filter_by(customer_type="business").first()
                or db.query(m.Customer).first())
        loc = db.query(m.ServiceLocation).filter_by(customer_id=cust.id).first()
        asset = db.query(m.Asset).filter_by(location_id=loc.id).first()
        sr = m.ServiceRequest(customer_id=cust.id, location_id=loc.id,
                              asset_id=asset.id if asset else None, channel="phone",
                              raw_text=raw, status="converted")
        db.add(sr)
        db.flush()
        triage = agent.triage(raw, settings.demo_vertical, "vip", "platinum")
        count = db.query(m.WorkOrder).count()
        wo = m.WorkOrder(
            wo_number=f"WO-EMG-{count}", request_id=sr.id, customer_id=cust.id, location_id=loc.id,
            asset_id=asset.id if asset else None, vertical=settings.demo_vertical,
            issue_category=crit.category, issue_subtype=crit.subtype, description=raw,
            priority="p1_critical", est_duration_min=triage["est_duration_min"],
            classification_confidence=triage["confidence"], status="triaged",
            sla_due_at=datetime.fromisoformat(triage["sla_due_at"]),
        )
        db.add(wo)
        db.flush()
        skill = db.query(m.Skill).filter_by(code=crit.skill_code).first()
        if skill:
            db.add(m.WorkOrderSkill(work_order_id=wo.id, skill_id=skill.id, min_level=crit.min_level))
        db.commit()
        hub.publish("alerts:sla", "emergency.created",
                    {"work_order_id": wo.id, "wo_number": wo.wo_number, "customer": cust.name})
        decision = dispatch.dispatch_work_order(db, wo, auto=True)
        return {"type": "emergency", "work_order_id": wo.id, "wo_number": wo.wo_number,
                "customer": cust.name, "triage": triage, "dispatch": decision}

    if body.type == "reschedule":
        wo = db.query(m.WorkOrder).filter(m.WorkOrder.status == "assigned").first()
        if not wo:
            return {"type": "reschedule", "note": "no assigned work to reschedule"}
        if wo.assigned_tech_id:
            tech = db.get(m.Technician, wo.assigned_tech_id)
            if tech:
                tech.assigned_minutes_today = max(0, tech.assigned_minutes_today - wo.est_duration_min)
        wo.assigned_tech_id = None
        dispatch._set_status(db, wo, "triaged", "customer", reason="customer reschedule")
        db.commit()
        reopt = dispatch.reoptimize(db, scope="single", trigger="reschedule")
        return {"type": "reschedule", "work_order": wo.wo_number, "reoptimized": reopt}

    return {"error": f"unknown disruption type: {body.type}"}


@router.get("/customers")
def list_customers(limit: int = 50, db: Session = Depends(get_session)):
    custs = db.query(m.Customer).limit(limit).all()
    out = []
    for c in custs:
        loc = db.query(m.ServiceLocation).filter_by(customer_id=c.id).first()
        out.append({"id": c.id, "name": c.name, "type": c.customer_type, "vip_tier": c.vip_tier,
                    "location_id": loc.id if loc else None})
    return {"items": out}
