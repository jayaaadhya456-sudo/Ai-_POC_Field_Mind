"""Technician APIs (06-API §4): today's jobs, status flow, AI-drafted report, attachments, parts."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from .. import models as m
from .. import storage
from ..ai import explain
from ..db import get_session
from ..realtime import hub
from ..schemas import PartsRequest, ReportRequest, StatusRequest
from ..services import dispatch
from ..timeutil import aware
from .common import get_wo

router = APIRouter(prefix="/api/v1", tags=["technician"])

# Server-enforced lifecycle (05-DB status enum / FR-9.2)
VALID_TRANSITIONS = {
    "assigned": {"accepted", "en_route", "cancelled"},
    "accepted": {"en_route", "cancelled"},
    "en_route": {"on_site", "cancelled"},
    "on_site": {"in_progress", "paused"},
    "in_progress": {"paused", "completed"},
    "paused": {"in_progress", "completed"},
    "completed": {"closed"},
}


def _current_tech(db: Session, technician_id: str | None) -> m.Technician:
    if technician_id:
        t = db.get(m.Technician, technician_id)
        if not t:
            raise HTTPException(404, "technician not found")
        return t
    t = db.query(m.Technician).order_by(m.Technician.name).first()  # demo default
    if not t:
        raise HTTPException(400, "no technicians seeded")
    return t


@router.get("/technicians")
def list_technicians(vertical: str | None = None, db: Session = Depends(get_session)):
    techs = db.query(m.Technician).filter_by(active=True).all()
    return {"items": [{
        "technician_id": t.id, "name": t.name, "zone": t.zone, "perf_score": t.perf_score,
        "ftfr": t.ftfr, "csat": t.csat, "load_pct": round(t.assigned_minutes_today / (8 * 60), 2),
        "location": {"lat": t.cur_lat, "lng": t.cur_lng},
    } for t in techs]}


@router.get("/technicians/me/jobs")
def my_jobs(technician_id: str | None = None, db: Session = Depends(get_session)):
    tech = _current_tech(db, technician_id)
    wos = (db.query(m.WorkOrder)
           .filter(m.WorkOrder.assigned_tech_id == tech.id,
                   m.WorkOrder.status.in_(["assigned", "accepted", "en_route", "on_site",
                                           "in_progress", "paused"]))
           .order_by(m.WorkOrder.scheduled_start).all())
    jobs = []
    for wo in wos:
        loc = db.get(m.ServiceLocation, wo.location_id)
        cust = db.get(m.Customer, wo.customer_id)
        parts = []
        for wop in db.query(m.WorkOrderPart).filter_by(work_order_id=wo.id).all():
            p = db.get(m.Part, wop.part_id)
            in_van = db.query(m.VanInventory).filter_by(technician_id=tech.id, part_id=wop.part_id).first()
            parts.append({"sku": p.sku, "name": p.name, "qty": wop.qty,
                          "in_van": bool(in_van and in_van.qty > 0)})
        asset = db.get(m.Asset, wo.asset_id) if wo.asset_id else None
        jobs.append({
            "work_order_id": wo.id, "wo_number": wo.wo_number, "status": wo.status,
            "priority": wo.priority, "issue": f"{wo.issue_category}/{wo.issue_subtype}",
            "description": wo.description, "est_duration_min": wo.est_duration_min,
            "scheduled_start": wo.scheduled_start.isoformat() if wo.scheduled_start else None,
            "sla_due_at": wo.sla_due_at.isoformat() if wo.sla_due_at else None,
            "customer": cust.name if cust else None,
            "address": loc.address if loc else None,
            "location": {"lat": loc.lat, "lng": loc.lng} if loc else None,
            "nav_url": (f"https://www.google.com/maps/dir/?api=1&destination={loc.lat},{loc.lng}"
                        if loc else None),
            "asset_history": _asset_history(db, asset) if asset else None,
            "required_parts": parts,
        })
    return {"technician": {"id": tech.id, "name": tech.name}, "date": datetime.now(timezone.utc).date().isoformat(),
            "jobs": jobs}


def _asset_history(db: Session, asset: m.Asset) -> dict:
    past = (db.query(m.WorkOrder)
            .filter(m.WorkOrder.asset_id == asset.id, m.WorkOrder.status == "closed")
            .order_by(m.WorkOrder.created_at.desc()).limit(3).all())
    return {
        "asset_type": asset.asset_type, "make": asset.make, "model": asset.model,
        "installed_at": asset.installed_at.isoformat() if asset.installed_at else None,
        "recent_visits": [{"wo_number": w.wo_number, "issue": w.issue_category,
                           "at": w.created_at.isoformat()} for w in past],
    }


@router.post("/work-orders/{wo_id}/status")
def update_status(wo_id: str, body: StatusRequest, db: Session = Depends(get_session)):
    wo = get_wo(db, wo_id)
    allowed = VALID_TRANSITIONS.get(wo.status, set())
    if body.status not in allowed:
        raise HTTPException(409, f"illegal transition {wo.status} -> {body.status} "
                                 f"(allowed: {sorted(allowed)})")
    tech = db.get(m.Technician, wo.assigned_tech_id) if wo.assigned_tech_id else None
    if body.location and tech:
        tech.cur_lat = body.location["lat"]
        tech.cur_lng = body.location["lng"]
        tech.location_updated_at = datetime.now(timezone.utc)
    if body.status == "completed":
        sched = aware(wo.scheduled_start)
        if sched:
            wo.actual_duration_min = int((datetime.now(timezone.utc) - sched)
                                         .total_seconds() / 60) or wo.est_duration_min
        wo.fixed_first_time = True
        if tech:
            tech.assigned_minutes_today = max(0, tech.assigned_minutes_today - wo.est_duration_min)
    dispatch._set_status(db, wo, body.status, "technician", actor_id=wo.assigned_tech_id or "")
    db.commit()
    payload = {"work_order_id": wo.id, "wo_number": wo.wo_number, "status": wo.status,
               "tech_location": body.location}
    hub.publish("dispatch:board", "work_order.status_changed", payload)
    hub.publish(f"track:{wo.id}", "status", payload)
    return {"ok": True, **payload}


@router.post("/work-orders/{wo_id}/report")
def submit_report(wo_id: str, body: ReportRequest, db: Session = Depends(get_session)):
    wo = get_wo(db, wo_id)
    drafted = body.work_performed
    ai_drafted = False
    if body.ai_assist and not body.work_performed:
        drafted = explain.draft_service_report(
            issue=f"{wo.issue_category}/{wo.issue_subtype}", notes=body.notes,
            parts_used=[p.get("sku", "") for p in body.parts_used], checklist=body.checklist)
        ai_drafted = True
    sig_url = storage.save_data_url(body.signature_data_url) if body.signature_data_url else ""
    report = m.ServiceReport(
        work_order_id=wo.id, technician_id=wo.assigned_tech_id or "",
        work_performed=drafted, diagnosis=body.diagnosis,
        time_on_site_min=wo.actual_duration_min or wo.est_duration_min,
        signature_url=sig_url or "", ai_drafted=ai_drafted,
    )
    db.add(report)
    if sig_url:
        db.add(m.WOAttachment(work_order_id=wo.id, kind="signature", url=sig_url,
                              uploaded_by=wo.assigned_tech_id or ""))
    for p in body.parts_used:
        part = db.query(m.Part).filter_by(sku=p.get("sku")).first()
        if part:
            db.add(m.WorkOrderPart(work_order_id=wo.id, part_id=part.id, qty=p.get("qty", 1),
                                   source="confirmed"))
    db.commit()
    return {"ok": True, "report_id": report.id, "ai_drafted": ai_drafted, "work_performed": drafted}


@router.post("/work-orders/{wo_id}/attachments")
async def upload_attachment(wo_id: str, file: UploadFile = File(...), kind: str = Form("photo"),
                            db: Session = Depends(get_session)):
    """Multipart photo/doc upload (06-API §4 / FR-9.4) -> object store + WOAttachment row."""
    wo = get_wo(db, wo_id)
    data = await file.read()
    ext = (file.filename or "bin").rsplit(".", 1)[-1] if file.filename and "." in file.filename else "bin"
    url = storage.save_bytes(data, ext)
    att = m.WOAttachment(work_order_id=wo.id, kind=kind, url=url,
                         uploaded_by=wo.assigned_tech_id or "")
    db.add(att)
    db.commit()
    hub.publish("dispatch:board", "attachment.uploaded",
                {"work_order_id": wo.id, "kind": kind, "url": url})
    return {"ok": True, "attachment_id": att.id, "url": url, "kind": kind,
            "size_bytes": len(data)}


@router.get("/work-orders/{wo_id}/attachments")
def list_attachments(wo_id: str, db: Session = Depends(get_session)):
    wo = get_wo(db, wo_id)
    atts = db.query(m.WOAttachment).filter_by(work_order_id=wo.id).all()
    return {"items": [{"id": a.id, "kind": a.kind, "url": a.url,
                       "at": a.at.isoformat()} for a in atts]}


@router.post("/work-orders/{wo_id}/parts-request")
def parts_request(wo_id: str, body: PartsRequest, db: Session = Depends(get_session)):
    wo = get_wo(db, wo_id)
    part = db.query(m.Part).filter_by(sku=body.part_sku).first()
    if not part:
        raise HTTPException(404, f"unknown part {body.part_sku}")
    depot = db.query(m.DepotInventory).filter(m.DepotInventory.part_id == part.id,
                                              m.DepotInventory.qty > 0).first()
    db.add(m.DispatchEvent(work_order_id=wo.id, event_type="parts_shortage",
                           payload=__import__("json").dumps({"sku": body.part_sku, "qty": body.qty,
                                                             "urgency": body.urgency})))
    db.commit()
    hub.publish("dispatch:board", "parts.requested",
                {"work_order_id": wo.id, "sku": body.part_sku, "available_at_depot": bool(depot)})
    return {"ok": True, "sku": body.part_sku, "available_at_depot": bool(depot),
            "fulfillment": "depot pickup" if depot else "backorder"}
