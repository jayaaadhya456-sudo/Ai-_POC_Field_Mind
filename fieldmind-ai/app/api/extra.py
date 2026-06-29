"""Additional endpoints completing the PRD: route/schedule (FR-4.3/8.4), notifications
(FR-10.x), customer-360 (FR-1.5), multi-visit (FR-2.5), warranty (FR-1.4), dynamic
checklists (FR-9.4), and work-order templates (FR-2.7)."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from .. import models as m
from ..config import settings
from ..db import get_session
from ..services import notification, schedule
from ..timeutil import aware
from ..verticals import get_checklist, get_template
from .common import get_wo

router = APIRouter(prefix="/api/v1", tags=["extended"])


# --- Schedule / routes (FR-4.3, FR-8.4) ---
@router.get("/schedule/board")
def schedule_board(db: Session = Depends(get_session)):
    return {"technicians": schedule.board_schedule(db)}


@router.get("/technicians/{tech_id}/route")
def tech_route(tech_id: str, db: Session = Depends(get_session)):
    return {"technician_id": tech_id, "route": schedule.sequence_route(db, tech_id)}


# --- Notifications (FR-10.x, FR-11.6) ---
@router.get("/notifications")
def notifications(limit: int = 40, db: Session = Depends(get_session)):
    return {"items": notification.list_notifications(db, limit)}


# --- Customer 360 (FR-1.5) ---
@router.get("/customers/{customer_id}/360")
def customer_360(customer_id: str, db: Session = Depends(get_session)):
    c = db.get(m.Customer, customer_id)
    if not c:
        from fastapi import HTTPException
        raise HTTPException(404, "customer not found")
    locs = db.query(m.ServiceLocation).filter_by(customer_id=c.id).all()
    assets = db.query(m.Asset).filter_by(customer_id=c.id).all()
    warranties = []
    for a in assets:
        for w in db.query(m.Warranty).filter_by(asset_id=a.id).all():
            warranties.append({"asset": a.asset_type, "type": w.type,
                               "active": w.end_date is None or aware(w.end_date) > datetime.now(timezone.utc),
                               "end_date": w.end_date.isoformat() if w.end_date else None})
    history = (db.query(m.WorkOrder).filter_by(customer_id=c.id)
               .order_by(m.WorkOrder.created_at.desc()).limit(20).all())
    open_wos = [h for h in history if h.status not in ("closed", "cancelled", "completed")]
    fb = db.query(m.CustomerFeedback).filter_by(customer_id=c.id).all()
    avg_rating = round(sum(f.rating for f in fb) / len(fb), 2) if fb else None
    return {
        "customer": {"id": c.id, "name": c.name, "type": c.customer_type, "vip_tier": c.vip_tier,
                     "contract_tier": c.contract_tier, "churn_risk": c.churn_risk,
                     "preferred_channel": c.preferred_channel, "avg_rating": avg_rating},
        "locations": [{"label": l.label, "address": l.address, "zone": l.zone} for l in locs],
        "assets": [{"id": a.id, "type": a.asset_type, "make": a.make, "model": a.model} for a in assets],
        "warranties": warranties,
        "open_work_orders": [{"wo_number": w.wo_number, "issue": w.issue_category,
                              "status": w.status, "priority": w.priority} for w in open_wos],
        "history_count": len(history),
        "repeat_failures": sum(1 for h in history if h.repeat_failure),
    }


# --- Multi-visit (FR-2.5) ---
class VisitPlan(BaseModel):
    visits: list[dict] | None = None  # [{label, required_skill}]


_DEFAULT_PLAN = [
    {"label": "survey", "required_skill": ""},
    {"label": "install", "required_skill": ""},
    {"label": "inspection", "required_skill": ""},
]


@router.post("/work-orders/{wo_id}/visits")
def create_visits(wo_id: str, body: VisitPlan, db: Session = Depends(get_session)):
    wo = get_wo(db, wo_id)
    plan = body.visits or _DEFAULT_PLAN
    wo.multi_visit = True
    out = []
    for i, v in enumerate(plan, start=1):
        jv = m.JobVisit(work_order_id=wo.id, visit_no=i, label=v.get("label", f"visit-{i}"),
                        required_skill=v.get("required_skill", ""), status="planned")
        db.add(jv)
        out.append({"visit_no": i, "label": jv.label})
    db.commit()
    return {"ok": True, "work_order_id": wo.id, "multi_visit": True, "visits": out}


@router.get("/work-orders/{wo_id}/visits")
def list_visits(wo_id: str, db: Session = Depends(get_session)):
    wo = get_wo(db, wo_id)
    visits = db.query(m.JobVisit).filter_by(work_order_id=wo.id).order_by(m.JobVisit.visit_no).all()
    return {"work_order_id": wo.id, "visits": [
        {"visit_no": v.visit_no, "label": v.label, "status": v.status,
         "technician_id": v.technician_id,
         "scheduled_start": v.scheduled_start.isoformat() if v.scheduled_start else None} for v in visits]}


# --- Dynamic checklist (FR-9.4) ---
@router.get("/work-orders/{wo_id}/checklist")
def get_wo_checklist(wo_id: str, db: Session = Depends(get_session)):
    wo = get_wo(db, wo_id)
    results = db.query(m.WOChecklistResult).filter_by(work_order_id=wo.id).all()
    done = {r.checklist_item: r.result for r in results}
    items = get_checklist(wo.issue_category)
    return {"work_order_id": wo.id, "items": [{"item": it, "result": done.get(it, "na")} for it in items]}


class ChecklistSubmit(BaseModel):
    results: list[dict]  # [{item, result, note}]


@router.post("/work-orders/{wo_id}/checklist")
def submit_wo_checklist(wo_id: str, body: ChecklistSubmit, db: Session = Depends(get_session)):
    wo = get_wo(db, wo_id)
    db.query(m.WOChecklistResult).filter_by(work_order_id=wo.id).delete()
    for r in body.results:
        db.add(m.WOChecklistResult(work_order_id=wo.id, checklist_item=r["item"],
                                   result=r.get("result", "na"), note=r.get("note", "")))
    db.commit()
    return {"ok": True, "saved": len(body.results)}


# --- WO templates (FR-2.7) ---
@router.get("/config/templates")
def template(category: str, subtype: str | None = None, vertical: str | None = None):
    return get_template(vertical or settings.demo_vertical, category, subtype)
