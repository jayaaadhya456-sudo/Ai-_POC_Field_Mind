"""Customer APIs (06-API §2): request intake, status, live tracking, feedback, reschedule."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models as m
from ..ai import agent, ml
from ..config import settings
from ..db import get_session
from ..geo import LatLng, travel_minutes
from ..realtime import hub
from ..schemas import CreateRequest, FeedbackRequest, RescheduleRequest
from ..services import dispatch, notification
from .common import get_wo, tech_summary

router = APIRouter(prefix="/api/v1", tags=["customer"])


def _resolve_customer(db: Session, req: CreateRequest):
    if req.customer_id:
        cust = db.get(m.Customer, req.customer_id)
        if not cust:
            raise HTTPException(404, f"customer not found: {req.customer_id}")
    else:  # demo convenience: first residential customer
        cust = db.query(m.Customer).filter_by(customer_type="residential").first()
        if not cust:
            raise HTTPException(400, "no customers seeded; run the seeder")
    loc = (db.get(m.ServiceLocation, req.location_id) if req.location_id
           else db.query(m.ServiceLocation).filter_by(customer_id=cust.id).first())
    asset = (db.get(m.Asset, req.asset_id) if req.asset_id
             else db.query(m.Asset).filter_by(location_id=loc.id).first() if loc else None)
    return cust, loc, asset


@router.post("/requests", status_code=201)
def create_request(req: CreateRequest, db: Session = Depends(get_session)):
    cust, loc, asset = _resolve_customer(db, req)
    vertical = req.vertical or (asset and _vertical_for_asset(asset)) or settings.demo_vertical

    sr = m.ServiceRequest(customer_id=cust.id, location_id=loc.id,
                          asset_id=asset.id if asset else None, channel=req.channel,
                          raw_text=req.raw_text, status="new")
    db.add(sr)
    db.flush()

    triage = agent.triage(req.raw_text, vertical, cust.vip_tier, cust.contract_tier)

    count = db.query(m.WorkOrder).count()
    wo = m.WorkOrder(
        wo_number=f"WO-{90000 + count}", request_id=sr.id, customer_id=cust.id,
        location_id=loc.id, asset_id=asset.id if asset else None, vertical=vertical,
        issue_category=triage["issue_category"], issue_subtype=triage["issue_subtype"],
        description=req.raw_text, priority=triage["priority"],
        est_duration_min=triage["est_duration_min"],
        classification_confidence=triage["confidence"], status="triaged",
        sla_due_at=datetime.fromisoformat(triage["sla_due_at"]),
    )
    db.add(wo)
    db.flush()
    _materialize_requirements(db, wo, triage)
    sr.status = "converted"
    db.commit()

    hub.publish("dispatch:board", "work_order.created",
                {"work_order_id": wo.id, "wo_number": wo.wo_number, "priority": wo.priority})

    decision = dispatch.dispatch_work_order(db, wo, auto=True)

    return {
        "request_id": sr.id, "status": "triaged", "work_order_id": wo.id, "wo_number": wo.wo_number,
        "ai_triage": triage, "dispatch": decision,
    }


def _vertical_for_asset(asset: m.Asset) -> str | None:
    from ..verticals import PACKS
    for key, pack in PACKS.items():
        if asset.asset_type in pack.asset_types:
            return key
    return None


def _materialize_requirements(db: Session, wo: m.WorkOrder, triage: dict) -> None:
    for s in triage["required_skills"]:
        skill = db.query(m.Skill).filter_by(code=s["code"]).first()
        if skill:
            db.add(m.WorkOrderSkill(work_order_id=wo.id, skill_id=skill.id,
                                    min_level=s["min_level"], mandatory=s.get("mandatory", True)))
    for p in triage["predicted_parts"]:
        part = db.query(m.Part).filter_by(sku=p["sku"]).first()
        if part:
            db.add(m.WorkOrderPart(work_order_id=wo.id, part_id=part.id, qty=p.get("qty", 1)))


@router.get("/requests/{request_id}/status")
def request_status(request_id: str, db: Session = Depends(get_session)):
    sr = db.get(m.ServiceRequest, request_id)
    if not sr:
        raise HTTPException(404, "request not found")
    wo = db.query(m.WorkOrder).filter_by(request_id=sr.id).first()
    if not wo:
        return {"request_id": sr.id, "status": sr.status, "work_order": None}
    tech = db.get(m.Technician, wo.assigned_tech_id) if wo.assigned_tech_id else None
    return {
        "request_id": sr.id, "status": sr.status, "work_order_id": wo.id,
        "work_order_status": wo.status, "priority": wo.priority,
        "eta": wo.scheduled_start.isoformat() if wo.scheduled_start else None,
        "technician": tech_summary(db, tech),
    }


@router.get("/work-orders/{wo_id}/track")
def track(wo_id: str, db: Session = Depends(get_session)):
    wo = get_wo(db, wo_id)
    tech = db.get(m.Technician, wo.assigned_tech_id) if wo.assigned_tech_id else None
    loc = db.get(m.ServiceLocation, wo.location_id)
    dist_km = None
    if tech:
        from ..geo import haversine_km
        dist_km = round(haversine_km(LatLng(tech.cur_lat, tech.cur_lng), LatLng(loc.lat, loc.lng)), 1)
    return {
        "work_order_id": wo.id, "wo_number": wo.wo_number, "status": wo.status,
        "technician": tech_summary(db, tech),
        "eta": wo.scheduled_start.isoformat() if wo.scheduled_start else None,
        "tech_location": {"lat": tech.cur_lat, "lng": tech.cur_lng} if tech else None,
        "destination": {"lat": loc.lat, "lng": loc.lng},
        "distance_remaining_km": dist_km,
    }


@router.post("/work-orders/{wo_id}/feedback")
def feedback(wo_id: str, body: FeedbackRequest, db: Session = Depends(get_session)):
    wo = get_wo(db, wo_id)
    # sentiment from the comment text (FR-7.5), blended with the star rating
    text_sent = ml.sentiment_score(body.comment)
    star_sent = (body.rating - 3) / 2
    sentiment = round((text_sent + star_sent) / 2 if body.comment else star_sent, 2)
    fb = m.CustomerFeedback(work_order_id=wo.id, customer_id=wo.customer_id, rating=body.rating,
                            comment=body.comment, sentiment=sentiment)
    db.add(fb)
    # feedback recalibrates the tech's CSAT + performance score (learning loop, 04-AI §6)
    if wo.assigned_tech_id:
        tech = db.get(m.Technician, wo.assigned_tech_id)
        if tech:
            tech.csat = round((tech.csat * 0.9) + (body.rating * 0.1), 2)
            tech.perf_score = ml.performance_score(tech.ftfr, tech.on_time_pct, tech.csat, tech.productivity)
    # negative-sentiment recovery task (UC-24): raise churn risk + alert manager
    cust = db.get(m.Customer, wo.customer_id)
    recovery = None
    if sentiment < -0.2 or body.rating <= 2:
        if cust:
            cust.churn_risk = min(0.95, (cust.churn_risk or 0.1) + 0.25)
        notification.notify(db, "info", work_order=wo, recipient_type="manager",
                            recipient_name="Service Manager", channel="app",
                            facts={"text": f"Recovery task: {cust.name if cust else 'customer'} gave "
                                           f"{body.rating}★ — propose goodwill action."})
        hub.publish("alerts:sla", "sentiment.recovery", {"work_order_id": wo.id, "rating": body.rating})
        recovery = "recovery_task_created"
    db.commit()
    hub.publish("dispatch:board", "feedback.received", {"work_order_id": wo.id, "rating": body.rating})
    return {"ok": True, "work_order_id": wo.id, "rating": body.rating, "sentiment": sentiment,
            "recovery": recovery}


@router.post("/work-orders/{wo_id}/reschedule")
def reschedule(wo_id: str, body: RescheduleRequest, db: Session = Depends(get_session)):
    wo = get_wo(db, wo_id)
    db.add(m.DispatchEvent(work_order_id=wo.id, event_type="reschedule",
                           payload=__import__("json").dumps({"windows": body.preferred_windows})))
    if wo.assigned_tech_id:
        tech = db.get(m.Technician, wo.assigned_tech_id)
        if tech:
            tech.assigned_minutes_today = max(0, tech.assigned_minutes_today - wo.est_duration_min)
    wo.assigned_tech_id = None
    dispatch._set_status(db, wo, "triaged", "customer", reason="customer reschedule")
    db.commit()
    reopt = dispatch.reoptimize(db, scope="single", trigger="reschedule")
    return {"ok": True, "work_order_id": wo.id, "reoptimized": reopt}
