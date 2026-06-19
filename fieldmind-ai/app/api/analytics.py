"""Analytics & KPI APIs (12-Metrics) incl. the before/after ROI comparison."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import models as m
from ..config import settings
from ..db import get_session
from ..services import baseline

router = APIRouter(prefix="/api/v1/analytics", tags=["analytics"])


@router.get("/before-after")
def before_after(vertical: str | None = None, db: Session = Depends(get_session)):
    return baseline.compare(db, vertical or settings.demo_vertical)


@router.get("/kpis")
def kpis(vertical: str | None = None, db: Session = Depends(get_session)):
    vertical = vertical or settings.demo_vertical
    closed = db.query(m.WorkOrder).filter(m.WorkOrder.vertical == vertical,
                                          m.WorkOrder.status == "closed").all()
    n = len(closed) or 1
    ftf = sum(1 for w in closed if w.fixed_first_time)
    on_time = sum(1 for w in closed if w.sla_due_at and w.scheduled_end and w.scheduled_end <= w.sla_due_at)
    avg_csat = db.query(func.avg(m.CustomerFeedback.rating)).scalar() or 0
    techs = db.query(m.Technician).filter_by(active=True).all()
    avg_util = round(sum(min(1.0, t.assigned_minutes_today / (8 * 60)) for t in techs) / max(1, len(techs)), 3)
    open_now = db.query(m.WorkOrder).filter(m.WorkOrder.status.in_(["new", "triaged"])).count()
    assigned_now = db.query(m.WorkOrder).filter(m.WorkOrder.status == "assigned").count()
    return {
        "vertical": vertical,
        "historical_jobs": len(closed),
        "ftfr": round(ftf / n, 3),
        "sla_compliance": round(on_time / n, 3),
        "avg_csat": round(float(avg_csat), 2),
        "technician_utilization": avg_util,
        "active_technicians": len(techs),
        "open_now": open_now,
        "assigned_now": assigned_now,
    }


@router.get("/summary")
def manager_summary(db: Session = Depends(get_session)):
    """Manager EOD assistant summary (10-POC Sprint 4)."""
    from ..ai import explain
    from ..services import dispatch
    risks = dispatch.sla_risks(db)
    k = kpis(db=db)
    context = {"kpis": k, "sla_risks": risks,
               "summary": (f"FTFR {int(k['ftfr']*100)}%, SLA {int(k['sla_compliance']*100)}%, "
                           f"utilization {int(k['technician_utilization']*100)}%, "
                           f"CSAT {k['avg_csat']}/5. {k['open_now']} open, {len(risks)} at risk.")}
    answer = explain.assistant_query("Summarize this morning and flag this afternoon's risks.", context)
    return {"summary": answer, "kpis": k, "at": datetime.now(timezone.utc).isoformat()}
