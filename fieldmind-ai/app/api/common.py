"""Shared router helpers: lookups + serialization."""
from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy.orm import Session

from .. import models as m


def get_wo(db: Session, id_or_number: str) -> m.WorkOrder:
    wo = db.get(m.WorkOrder, id_or_number)
    if wo is None:
        wo = db.query(m.WorkOrder).filter_by(wo_number=id_or_number).first()
    if wo is None:
        raise HTTPException(status_code=404, detail=f"work order not found: {id_or_number}")
    return wo


def tech_summary(db: Session, tech: m.Technician | None) -> dict | None:
    if tech is None:
        return None
    return {
        "technician_id": tech.id, "name": tech.name, "rating": tech.csat,
        "ftfr": tech.ftfr, "perf_score": tech.perf_score, "zone": tech.zone,
        "photo_url": tech.photo_url,
        "location": {"lat": tech.cur_lat, "lng": tech.cur_lng},
    }


def wo_summary(db: Session, wo: m.WorkOrder) -> dict:
    cust = db.get(m.Customer, wo.customer_id)
    loc = db.get(m.ServiceLocation, wo.location_id)
    return {
        "work_order_id": wo.id, "wo_number": wo.wo_number, "vertical": wo.vertical,
        "issue_category": wo.issue_category, "issue_subtype": wo.issue_subtype,
        "description": wo.description, "priority": wo.priority, "status": wo.status,
        "est_duration_min": wo.est_duration_min,
        "sla_due_at": wo.sla_due_at.isoformat() if wo.sla_due_at else None,
        "scheduled_start": wo.scheduled_start.isoformat() if wo.scheduled_start else None,
        "classification_confidence": wo.classification_confidence,
        "assigned_tech_id": wo.assigned_tech_id,
        "is_warranty": wo.is_warranty, "repeat_failure": wo.repeat_failure,
        "multi_visit": wo.multi_visit, "route_seq": wo.route_seq,
        "customer": {"id": cust.id, "name": cust.name, "vip_tier": cust.vip_tier} if cust else None,
        "location": {"address": loc.address, "lat": loc.lat, "lng": loc.lng, "zone": loc.zone} if loc else None,
    }
