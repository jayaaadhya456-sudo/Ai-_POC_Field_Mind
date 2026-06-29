"""Dispatcher APIs (06-API §3): queue, recommendation drawer, assign, override, SLA risks, copilot."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import models as m
from ..ai import explain, ml
from ..db import get_session
from ..schemas import AssignRequest, AssistantQuery, OverrideRequest
from ..services import dispatch
from .common import get_wo, wo_summary

router = APIRouter(prefix="/api/v1", tags=["dispatcher"])


@router.get("/dispatch/queue")
def queue(vertical: str | None = None, db: Session = Depends(get_session)):
    q = db.query(m.WorkOrder).filter(m.WorkOrder.status.in_(["new", "triaged"]))
    if vertical:
        q = q.filter(m.WorkOrder.vertical == vertical)
    items = []
    now = datetime.now(timezone.utc)
    for wo in q.order_by(m.WorkOrder.priority, m.WorkOrder.sla_due_at).all():
        rec = dispatch.recommend(db, wo, persist=False)
        recommended = rec.get("recommended")
        sla_risk = ml.sla_breach_probability(
            wo.sla_due_at or now, wo.est_duration_min,
            recommended["objective_breakdown"]["travel_min"] if recommended else 30, now)
        items.append({
            **wo_summary(db, wo),
            "sla_risk": sla_risk,
            "recommendation": {
                "technician_id": recommended["technician_id"],
                "technician_name": recommended["technician_name"],
                "confidence": recommended["confidence"],
                "decision_mode": "recommend",
            } if recommended else None,
        })
    return {"items": items, "count": len(items), "next_cursor": None}


@router.get("/work-orders/{wo_id}/recommendation")
def recommendation(wo_id: str, db: Session = Depends(get_session)):
    wo = get_wo(db, wo_id)
    rec = dispatch.recommend(db, wo, persist=True)
    return rec


@router.post("/work-orders/{wo_id}/assign")
def assign(wo_id: str, body: AssignRequest, db: Session = Depends(get_session)):
    wo = get_wo(db, wo_id)
    rec_row = (db.query(m.AIRecommendation).filter_by(work_order_id=wo.id)
               .order_by(m.AIRecommendation.created_at.desc()).first())
    mode = "approved" if (rec_row and rec_row.recommended_tech_id == body.technician_id) else body.mode
    result = dispatch.commit_assignment(db, wo, body.technician_id, mode, "dispatcher",
                                        rec_row.id if rec_row else None,
                                        reason="dispatcher accepted recommendation"
                                        if mode == "approved" else "manual assignment")
    return {"ok": True, "assignment": result}


@router.post("/work-orders/{wo_id}/override")
def override(wo_id: str, body: OverrideRequest, db: Session = Depends(get_session)):
    wo = get_wo(db, wo_id)
    return dispatch.override(db, wo, body.technician_id, body.reason)


@router.get("/dispatch/sla-risks")
def sla_risks(vertical: str | None = None, db: Session = Depends(get_session)):
    return {"items": dispatch.sla_risks(db, vertical)}


@router.post("/assistant/query")
def assistant(body: AssistantQuery, db: Session = Depends(get_session)):
    risks = dispatch.sla_risks(db)
    open_count = db.query(m.WorkOrder).filter(m.WorkOrder.status.in_(["new", "triaged"])).count()
    assigned_count = db.query(m.WorkOrder).filter(m.WorkOrder.status == "assigned").count()
    completed = db.query(m.WorkOrder).filter(m.WorkOrder.status.in_(["completed", "closed"])).count()
    context = {
        "sla_risks": risks,
        "open_work_orders": open_count,
        "assigned": assigned_count,
        "completed_today": completed,
        "summary": f"{open_count} open, {assigned_count} assigned, {completed} completed; "
                   f"{len(risks)} at SLA risk.",
    }
    answer = explain.assistant_query(body.query, context)
    cited = [{"work_order_id": r["work_order_id"], "wo_number": r["wo_number"]} for r in risks[:5]]
    return {"query": body.query, "answer": answer, "references": cited, "context": context}
