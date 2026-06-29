"""AI plane APIs (06-API §5): triage, best-technician, predict-eta, explain, reoptimize, forecast."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models as m
from ..ai import agent
from ..config import settings
from ..db import get_session
from ..geo import LatLng, traffic_label, travel_minutes
from ..schemas import (
    BestTechRequest,
    ForecastRequest,
    PredictEtaRequest,
    ReoptimizeRequest,
    TriageRequest,
)
from ..services import dispatch
from .common import get_wo

router = APIRouter(prefix="/api/v1/ai", tags=["ai"])


@router.post("/triage")
def triage(body: TriageRequest, db: Session = Depends(get_session)):
    vip, tier, vertical = "standard", "silver", body.vertical or settings.demo_vertical
    if body.customer_id:
        cust = db.get(m.Customer, body.customer_id)
        if cust:
            vip, tier = cust.vip_tier, cust.contract_tier
    if body.asset_id:
        asset = db.get(m.Asset, body.asset_id)
        if asset:
            from ..verticals import PACKS
            for key, pack in PACKS.items():
                if asset.asset_type in pack.asset_types:
                    vertical = key
    return agent.triage(body.raw_text, vertical, vip, tier)


@router.post("/best-technician")
def best_technician(body: BestTechRequest, db: Session = Depends(get_session)):
    wo = get_wo(db, body.work_order_id)
    return dispatch.recommend(db, wo, weights=body.weights, persist=True)


@router.post("/predict-eta")
def predict_eta(body: PredictEtaRequest, db: Session = Depends(get_session)):
    from .. import maps

    tech = db.get(m.Technician, body.technician_id)
    if not tech:
        raise HTTPException(404, "technician not found")
    factor = dispatch._traffic_factor(tech.zone)
    res = maps.eta(LatLng(tech.cur_lat, tech.cur_lng),
                   LatLng(body.destination["lat"], body.destination["lng"]), factor)
    eta_at = datetime.now(timezone.utc) + timedelta(minutes=res["travel_min"])
    return {"eta": eta_at.isoformat(), "travel_min": res["travel_min"], "traffic": res["traffic"],
            "maps_provider": res["provider"]}


@router.get("/explain/{wo_id}")
def explain_wo(wo_id: str, db: Session = Depends(get_session)):
    wo = get_wo(db, wo_id)
    rec = (db.query(m.AIRecommendation).filter_by(work_order_id=wo.id)
           .order_by(m.AIRecommendation.created_at.desc()).first())
    if not rec:
        # produce one on demand
        return dispatch.recommend(db, wo, persist=True)
    tech = db.get(m.Technician, rec.recommended_tech_id) if rec.recommended_tech_id else None
    alts = (db.query(m.AIRecCandidate).filter_by(recommendation_id=rec.id)
            .order_by(m.AIRecCandidate.rank).all())
    from ..ai import rag
    citations = rag.retrieve(f"{tech.name if tech else ''} {wo.issue_category} {wo.issue_subtype}", k=3)
    return {
        "work_order_id": wo.id, "wo_number": wo.wo_number,
        "recommended": {
            "technician_id": rec.recommended_tech_id,
            "technician_name": tech.name if tech else None,
            "confidence": rec.confidence,
            "objective_breakdown": json.loads(rec.objective_breakdown),
            "explanation": rec.explanation_text, "citations": citations,
        },
        "alternatives": [{"technician_id": a.technician_id, "rank": a.rank, "score": a.score,
                          "reason_not_chosen": a.reason_not_chosen, "travel_min": a.travel_min,
                          "skill_match": a.skill_match, "load_pct": a.load_pct} for a in alts],
        "model_versions": json.loads(rec.model_versions),
    }


@router.post("/reoptimize")
def reoptimize(body: ReoptimizeRequest, db: Session = Depends(get_session)):
    return dispatch.reoptimize(db, body.scope, body.region, body.trigger, body.weights)


@router.post("/forecast-demand")
def forecast_demand(body: ForecastRequest, db: Session = Depends(get_session)):
    """Simple history-based forecast: avg daily volume in region * seasonality, by horizon."""
    since = datetime.now(timezone.utc) - timedelta(days=60)
    rows = (db.query(m.WorkOrder).join(m.ServiceLocation, m.WorkOrder.location_id == m.ServiceLocation.id)
            .filter(m.ServiceLocation.zone == body.region, m.WorkOrder.created_at >= since).all())
    daily = max(1.0, len(rows) / 60.0)
    forecast = []
    base_day = datetime.now(timezone.utc).date()
    weekday_factor = [1.05, 1.1, 1.0, 1.0, 1.15, 0.7, 0.6]
    for d in range(body.horizon_days):
        day = base_day + timedelta(days=d + 1)
        factor = weekday_factor[day.weekday()]
        forecast.append({"date": day.isoformat(), "expected_jobs": round(daily * factor, 1)})
    return {"region": body.region, "skill": body.skill, "baseline_daily": round(daily, 1),
            "forecast": forecast}
