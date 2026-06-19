"""Dispatch Orchestrator (03-Arch §5, 04-AI §2) — the brain stem.

Assembles facts from the domain stores, invokes the optimizer, generates the grounded
explanation, applies the confidence gate + autonomy policy, commits assignments, handles
overrides (captured as learning signals), and re-optimizes on disruptions.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from .. import models as m
from . import notification, schedule
from ..ai import explain, ml, rag
from ..ai.optimizer import (
    DEFAULT_WEIGHTS,
    JobInput,
    TechInput,
    optimize_assignment,
    optimize_batch,
)
from ..config import settings
from ..realtime import hub
from ..timeutil import aware
from ..verticals import get_pack

# Global demo state: city-wide traffic multiplier + per-zone overrides (disruptions raise these).
TRAFFIC = {"global": 1.4, "zones": {}}

# Autonomy policy (06-API §6, 04-AI §2.5). Per-priority: auto-commit on high confidence, or
# require human review. P1 emergencies stay auto in the demo but are flagged + alerted.
AUTONOMY_POLICY = {
    "p1_critical": "auto",      # reroute immediately; alert dispatcher
    "p2_high": "auto",
    "p3_normal": "auto",
    "p4_low": "auto",
}


def set_autonomy(priority: str, mode: str) -> None:
    AUTONOMY_POLICY[priority] = mode


def _traffic_factor(zone: str) -> float:
    return TRAFFIC["zones"].get(zone, TRAFFIC["global"])


# ---------------------------------------------------------------------------
# Fact assembly (the agent's tools, DB-backed)
# ---------------------------------------------------------------------------
def _required_skill(db: Session, wo: m.WorkOrder) -> tuple[str, int]:
    wos = db.query(m.WorkOrderSkill).filter_by(work_order_id=wo.id).first()
    if wos:
        skill = db.get(m.Skill, wos.skill_id)
        return (skill.code if skill else "", wos.min_level)
    # fall back to the taxonomy if skills were not materialised
    pack = get_pack(wo.vertical)
    issue = pack.find_issue(wo.issue_category, wo.issue_subtype)
    return (issue.skill_code, issue.min_level) if issue else ("", 3)


def _required_parts(db: Session, wo: m.WorkOrder) -> list[str]:
    skus = []
    for wop in db.query(m.WorkOrderPart).filter_by(work_order_id=wo.id).all():
        part = db.get(m.Part, wop.part_id)
        if part:
            skus.append(part.sku)
    if not skus:
        pack = get_pack(wo.vertical)
        issue = pack.find_issue(wo.issue_category, wo.issue_subtype)
        if issue:
            skus = list(issue.parts)
    return skus


def build_job_input(db: Session, wo: m.WorkOrder, now: datetime | None = None) -> JobInput:
    now = now or datetime.now(timezone.utc)
    loc = db.get(m.ServiceLocation, wo.location_id)
    skill_code, min_level = _required_skill(db, wo)
    pack = get_pack(wo.vertical)
    issue = pack.find_issue(wo.issue_category, wo.issue_subtype)
    cert = issue.required_cert if issue else None
    slack = ((aware(wo.sla_due_at) or now) - now).total_seconds() / 60.0
    # continuity: prefer a tech who serviced this customer's asset before
    pref = None
    if wo.asset_id:
        prev = (db.query(m.WorkOrder)
                .filter(m.WorkOrder.asset_id == wo.asset_id, m.WorkOrder.status == "closed",
                        m.WorkOrder.assigned_tech_id.isnot(None))
                .order_by(m.WorkOrder.created_at.desc()).first())
        if prev:
            pref = prev.assigned_tech_id
    return JobInput(
        work_order_id=wo.id, lat=loc.lat, lng=loc.lng, zone=loc.zone,
        required_skill=skill_code, min_level=min_level, required_cert=cert,
        required_parts=_required_parts(db, wo), est_duration_min=wo.est_duration_min,
        sla_slack_min=slack, priority=wo.priority, preferred_tech_id=pref,
    )


def build_candidates(db: Session, vertical: str, now: datetime | None = None) -> list[TechInput]:
    now = now or datetime.now(timezone.utc)
    depot_parts = {db.get(m.Part, d.part_id).sku for d in db.query(m.DepotInventory).filter(m.DepotInventory.qty > 0).all()}
    techs = db.query(m.Technician).filter_by(active=True).all()
    cap_min = 8 * 60.0
    out: list[TechInput] = []
    for t in techs:
        skill_levels = {}
        for ts in db.query(m.TechSkill).filter_by(technician_id=t.id).all():
            sk = db.get(m.Skill, ts.skill_id)
            if sk:
                skill_levels[sk.code] = max(skill_levels.get(sk.code, 0), ts.level)
        certs = set()
        for cert in db.query(m.TechCertification).filter_by(technician_id=t.id).all():
            exp = aware(cert.expires_at)
            if exp is None or exp > now:
                certs.add(cert.cert_code)
        van = set()
        for vi in db.query(m.VanInventory).filter(m.VanInventory.technician_id == t.id, m.VanInventory.qty > 0).all():
            p = db.get(m.Part, vi.part_id)
            if p:
                van.add(p.sku)
        out.append(TechInput(
            technician_id=t.id, name=t.name, lat=t.cur_lat, lng=t.cur_lng, zone=t.zone,
            skill_levels=skill_levels, certs=certs, van_parts=van, depot_parts=depot_parts,
            load_pct=min(1.0, t.assigned_minutes_today / cap_min), perf_score=t.perf_score,
            ftfr=t.ftfr, available=t.active, traffic_factor=_traffic_factor(t.zone),
        ))
    return out


# ---------------------------------------------------------------------------
# Recommendation + confidence
# ---------------------------------------------------------------------------
def _confidence(best_score: float, margin: float, n_feasible: int) -> float:
    if n_feasible == 0:
        return 0.0
    conf = 0.55 + 0.35 * best_score + 0.6 * max(0.0, margin)
    if n_feasible == 1:
        conf = max(conf, 0.85)
    return round(min(0.98, conf), 2)


def recommend(db: Session, wo: m.WorkOrder, weights: dict | None = None,
              persist: bool = True) -> dict:
    job = build_job_input(db, wo)
    cands = build_candidates(db, wo.vertical)
    result = optimize_assignment(job, cands, weights, top_n=4)
    rec = result["recommended"]
    if rec is None:
        return {"work_order_id": wo.id, "recommended": None,
                "reason": "no feasible technician (hard constraints)",
                "infeasible_count": result["infeasible_count"]}

    alts = result["alternatives"]
    margin = rec.score - (alts[0].score if alts else max(0.0, rec.score - 0.25))
    n_feasible = len(cands) - result["infeasible_count"]
    confidence = _confidence(rec.score, margin, n_feasible)

    # grounded explanation facts
    tech = db.get(m.Technician, rec.technician_id)
    ts = db.query(m.TechSkill).filter_by(technician_id=tech.id).all()
    skill_code = job.required_skill
    skill = db.query(m.Skill).filter_by(code=skill_code).first()
    level = next((x.level for x in ts if skill and x.skill_id == skill.id), None)
    years = next((x.years for x in ts if skill and x.skill_id == skill.id), None)
    facts = {
        "name": tech.name,
        "skill_name": skill.name if skill else skill_code,
        "level": level, "years": years,
        "travel_min": rec.travel_min,
        "parts": [p for p in job.required_parts if p in {db.get(m.Part, vi.part_id).sku
                  for vi in db.query(m.VanInventory).filter_by(technician_id=tech.id).all()}],
        "ftfr": tech.ftfr, "sla_slack_min": job.sla_slack_min, "load_pct": rec.load_pct,
    }
    # RAG: retrieve grounding context (tech profile / similar resolved cases) so the
    # explanation can cite real sources, not model priors (04-AI §5).
    rag_query = f"{tech.name} {facts['skill_name']} {wo.issue_category} {wo.issue_subtype}"
    citations = (rag.retrieve(tech.name, collections=("tech_profiles",), k=1)
                 + rag.retrieve(rag_query, collections=("resolved_cases", "policies_sla"), k=2))
    facts["context"] = [c["text"] for c in citations]
    explanation = explain.explain_assignment(facts)

    out = {
        "work_order_id": wo.id,
        "recommended": {
            "technician_id": rec.technician_id, "technician_name": rec.name,
            "confidence": confidence, "objective_breakdown": rec.breakdown,
            "explanation": explanation, "citations": citations,
        },
        "alternatives": [
            {"technician_id": a.technician_id, "name": a.name, "rank": i + 2,
             "score": a.score, "reason_not_chosen": a.reason_not_chosen,
             "travel_min": a.travel_min, "skill_match": a.skill_match, "load_pct": a.load_pct}
            for i, a in enumerate(alts)
        ],
        "solver": result["solver"], "weights": result["weights"],
    }

    if persist:
        ai_rec = m.AIRecommendation(
            work_order_id=wo.id, recommended_tech_id=rec.technician_id, confidence=confidence,
            objective_breakdown=json.dumps(rec.breakdown), explanation_text=explanation,
            model_versions=json.dumps(ml.model_versions()),
        )
        db.add(ai_rec)
        db.flush()
        for i, a in enumerate(alts):
            db.add(m.AIRecCandidate(recommendation_id=ai_rec.id, technician_id=a.technician_id,
                                    rank=i + 2, score=a.score, reason_not_chosen=a.reason_not_chosen,
                                    travel_min=a.travel_min, skill_match=a.skill_match, load_pct=a.load_pct))
        db.add(m.PredictionLog(model_name="sla_breach", work_order_id=wo.id,
                               input_features=json.dumps({"slack": job.sla_slack_min}),
                               output=json.dumps({"prob": ml.sla_breach_probability(
                                   wo.sla_due_at or datetime.now(timezone.utc),
                                   wo.est_duration_min, rec.travel_min)})))
        db.commit()
        out["recommendation_id"] = ai_rec.id
    return out


# ---------------------------------------------------------------------------
# Commit / dispatch
# ---------------------------------------------------------------------------
def _set_status(db: Session, wo: m.WorkOrder, to: str, actor_type: str, actor_id: str = "",
                reason: str = "") -> None:
    db.add(m.WOStatusHistory(work_order_id=wo.id, from_status=wo.status, to_status=to,
                             actor_type=actor_type, actor_id=actor_id, reason=reason))
    wo.status = to


def commit_assignment(db: Session, wo: m.WorkOrder, tech_id: str, mode: str, decided_by: str,
                      recommendation_id: str | None = None, reason: str = "",
                      overridden: bool = False) -> dict:
    from ..geo import LatLng, travel_minutes

    tech = db.get(m.Technician, tech_id)
    loc = db.get(m.ServiceLocation, wo.location_id)
    travel = travel_minutes(LatLng(tech.cur_lat, tech.cur_lng), LatLng(loc.lat, loc.lng),
                            _traffic_factor(loc.zone))
    now = datetime.now(timezone.utc)
    start = now + timedelta(minutes=travel)
    wo.assigned_tech_id = tech_id
    wo.scheduled_start = start
    wo.scheduled_end = start + timedelta(minutes=wo.est_duration_min)
    _set_status(db, wo, "assigned", "ai" if decided_by == "ai" else "dispatcher",
                actor_id=decided_by, reason=reason)
    tech.assigned_minutes_today += int(wo.est_duration_min + travel)
    db.add(m.DispatchDecision(work_order_id=wo.id, recommendation_id=recommendation_id,
                              final_tech_id=tech_id, decision_mode=mode, overridden=overridden,
                              override_reason=reason, decided_by=decided_by))
    db.commit()

    # sequence the tech's day into an ordered route (FR-4.3) + notify the customer (FR-10.2)
    schedule.sequence_route(db, tech_id)
    db.refresh(wo)
    notification.notify_assignment(db, wo, tech)

    payload = {"work_order_id": wo.id, "wo_number": wo.wo_number, "technician_id": tech_id,
               "technician_name": tech.name, "mode": mode, "status": wo.status,
               "route_seq": wo.route_seq,
               "scheduled_start": wo.scheduled_start.isoformat() if wo.scheduled_start else None}
    hub.publish("dispatch:board", "work_order.assigned", payload)
    hub.publish(f"tech:{tech_id}", "assignment.new", payload)
    return payload


_PRIO_ORDER = ["p1_critical", "p2_high", "p3_normal", "p4_low"]


def enrich_work_order(db: Session, wo: m.WorkOrder) -> dict:
    """Warranty routing (FR-1.4/UC-5) + repeat-failure escalation (FR-7.4/UC-6)."""
    flags = {"is_warranty": False, "repeat_failure": False}
    if wo.asset_id:
        asset = db.get(m.Asset, wo.asset_id)
        # warranty: active coverage -> bill manufacturer
        war = db.query(m.Warranty).filter_by(asset_id=wo.asset_id).first()
        if war and (war.end_date is None or aware(war.end_date) > datetime.now(timezone.utc)):
            wo.is_warranty = True
            flags["is_warranty"] = True
        # repeat failure: prior closed WOs on this asset in 30 days
        since = datetime.now(timezone.utc) - timedelta(days=30)
        prior = (db.query(m.WorkOrder)
                 .filter(m.WorkOrder.asset_id == wo.asset_id, m.WorkOrder.status == "closed",
                         m.WorkOrder.id != wo.id).all())
        recent = [w for w in prior if aware(w.created_at) and aware(w.created_at) >= since]
        age_days = (datetime.now(timezone.utc) - aware(asset.installed_at)).days if (asset and asset.installed_at) else None
        rf = ml.repeat_failure_risk(len(recent), age_days)
        if rf["repeat_failure"]:
            wo.repeat_failure = True
            flags.update(rf)
            # escalate priority one level + flag churn risk on the customer
            idx = max(0, _PRIO_ORDER.index(wo.priority) - 1)
            wo.priority = _PRIO_ORDER[idx]
            cust = db.get(m.Customer, wo.customer_id)
            if cust:
                cust.churn_risk = min(0.95, (cust.churn_risk or 0.1) + 0.2)
            db.add(m.DispatchEvent(work_order_id=wo.id, event_type="reoptimize",
                                   payload=json.dumps({"trigger": "repeat_failure"}),
                                   impact=json.dumps(rf)))
    db.commit()
    return flags


def preempt_for_emergency(db: Session, wo: m.WorkOrder, tech_id: str) -> list[str]:
    """A P1 emergency can bump a tech's lower-priority, not-yet-started jobs (FR-4.9)."""
    bumped = []
    others = (db.query(m.WorkOrder)
              .filter(m.WorkOrder.assigned_tech_id == tech_id,
                      m.WorkOrder.status.in_(["assigned", "accepted"]),
                      m.WorkOrder.id != wo.id).all())
    for ow in others:
        if _PRIO_ORDER.index(ow.priority) > _PRIO_ORDER.index("p2_high"):  # p3/p4 only
            tech = db.get(m.Technician, tech_id)
            if tech:
                tech.assigned_minutes_today = max(0, tech.assigned_minutes_today - ow.est_duration_min)
            ow.assigned_tech_id = None
            _set_status(db, ow, "triaged", "ai", reason=f"pre-empted by emergency {wo.wo_number}")
            bumped.append(ow.wo_number)
    if bumped:
        db.commit()
        reoptimize(db, scope="region", trigger="emergency_preempt")
    return bumped


def dispatch_work_order(db: Session, wo: m.WorkOrder, auto: bool = True,
                        weights: dict | None = None) -> dict:
    """Full decide: enrich -> recommend -> confidence gate + autonomy policy -> maybe commit."""
    enrich_work_order(db, wo)
    rec = recommend(db, wo, weights)
    if not rec.get("recommended"):
        _set_status(db, wo, "escalated", "ai", reason=rec.get("reason", "no feasible tech"))
        db.commit()
        hub.publish("alerts:sla", "dispatch.escalated", {"work_order_id": wo.id, "reason": rec.get("reason")})
        return {**rec, "decision": "escalated_human_review"}

    confidence = rec["recommended"]["confidence"]
    policy = AUTONOMY_POLICY.get(wo.priority, "auto")
    gate_ok = confidence >= settings.autonomy_confidence_threshold

    if auto and policy == "auto" and gate_ok:
        commit = commit_assignment(db, wo, rec["recommended"]["technician_id"], "auto_commit",
                                   "ai", rec.get("recommendation_id"),
                                   reason="auto-committed (confidence>=threshold)")
        rec["decision"] = "auto_committed"
        rec["assignment"] = commit
        if wo.priority == "p1_critical":
            bumped = preempt_for_emergency(db, wo, rec["recommended"]["technician_id"])
            notification.notify_emergency(db, wo)
            rec["preempted"] = bumped
            hub.publish("alerts:sla", "emergency.dispatched", {**commit, "preempted": bumped})
    else:
        _set_status(db, wo, "triaged", "ai", reason="awaiting dispatcher approval (gate)")
        db.commit()
        rec["decision"] = "recommend_human_review"
        hub.publish("dispatch:board", "recommendation.ready",
                    {"work_order_id": wo.id, "wo_number": wo.wo_number,
                     "technician_name": rec["recommended"]["technician_name"], "confidence": confidence})
    return rec


def override(db: Session, wo: m.WorkOrder, tech_id: str, reason: str) -> dict:
    """Dispatcher overrides the AI. Captured as a learning signal; re-optimise the rest."""
    # release prior tech's load
    if wo.assigned_tech_id:
        prev = db.get(m.Technician, wo.assigned_tech_id)
        if prev:
            prev.assigned_minutes_today = max(0, prev.assigned_minutes_today - wo.est_duration_min)
    rec_row = (db.query(m.AIRecommendation).filter_by(work_order_id=wo.id)
               .order_by(m.AIRecommendation.created_at.desc()).first())
    result = commit_assignment(db, wo, tech_id, "overridden", "dispatcher",
                               rec_row.id if rec_row else None, reason=reason, overridden=True)
    db.add(m.DispatchEvent(work_order_id=wo.id, event_type="reoptimize",
                           payload=json.dumps({"trigger": "override", "reason": reason}),
                           impact=json.dumps({"learning_signal": True})))
    db.commit()
    hub.publish("dispatch:board", "assignment.overridden",
                {"work_order_id": wo.id, "technician_id": tech_id, "reason": reason})
    reopt = reoptimize(db, scope="region", region=None, trigger="override")
    return {"override": result, "reoptimized": reopt, "learning_signal_logged": True}


# ---------------------------------------------------------------------------
# SLA risk + re-optimization (adaptation)
# ---------------------------------------------------------------------------
def sla_risks(db: Session, vertical: str | None = None) -> list[dict]:
    now = datetime.now(timezone.utc)
    q = db.query(m.WorkOrder).filter(m.WorkOrder.status.in_(
        ["new", "triaged", "assigned", "accepted", "en_route", "on_site", "in_progress"]))
    if vertical:
        q = q.filter(m.WorkOrder.vertical == vertical)
    risks = []
    for wo in q.all():
        if not wo.sla_due_at:
            continue
        travel = 0.0
        if wo.assigned_tech_id:
            tech = db.get(m.Technician, wo.assigned_tech_id)
            loc = db.get(m.ServiceLocation, wo.location_id)
            from ..geo import LatLng, travel_minutes
            travel = travel_minutes(LatLng(tech.cur_lat, tech.cur_lng), LatLng(loc.lat, loc.lng),
                                    _traffic_factor(loc.zone))
        prob = ml.sla_breach_probability(aware(wo.sla_due_at), wo.est_duration_min, travel, now)
        if prob >= 0.4:
            risks.append({
                "work_order_id": wo.id, "wo_number": wo.wo_number, "priority": wo.priority,
                "sla_due_at": aware(wo.sla_due_at).isoformat(), "sla_risk": prob, "status": wo.status,
                "recommended_action": "reassign to nearer tech" if not wo.assigned_tech_id
                else "expedite / reassign",
            })
    risks.sort(key=lambda r: r["sla_risk"], reverse=True)
    return risks


def reoptimize(db: Session, scope: str = "region", region: str | None = None,
               trigger: str = "manual", weights: dict | None = None) -> dict:
    """Re-solve unassigned/at-risk open work for a region (03-Arch §6)."""
    now = datetime.now(timezone.utc)
    q = db.query(m.WorkOrder).filter(m.WorkOrder.status.in_(["new", "triaged"]))
    open_wos = []
    for wo in q.all():
        loc = db.get(m.ServiceLocation, wo.location_id)
        if region and loc.zone != region:
            continue
        open_wos.append(wo)
    if not open_wos:
        db.add(m.DispatchEvent(event_type="reoptimize",
                               payload=json.dumps({"scope": scope, "region": region, "trigger": trigger}),
                               impact=json.dumps({"affected": 0})))
        db.commit()
        return {"trigger": trigger, "region": region, "affected": 0, "assignments": []}

    jobs = [build_job_input(db, wo) for wo in open_wos]
    cands = build_candidates(db, open_wos[0].vertical)
    batch = optimize_batch(jobs, cands, weights)
    committed = []
    for a in batch["assignments"]:
        if not a.get("technician_id"):
            continue
        wo = db.get(m.WorkOrder, a["work_order_id"])
        rec_row = (db.query(m.AIRecommendation).filter_by(work_order_id=wo.id)
                   .order_by(m.AIRecommendation.created_at.desc()).first())
        commit_assignment(db, wo, a["technician_id"], "auto_commit", "ai",
                          rec_row.id if rec_row else None, reason=f"re-optimization ({trigger})")
        committed.append(a)
    db.add(m.DispatchEvent(event_type="reoptimize",
                           payload=json.dumps({"scope": scope, "region": region, "trigger": trigger}),
                           impact=json.dumps({"affected": len(committed),
                                              "total_travel_min": batch["total_travel_min"]})))
    db.commit()
    hub.publish("dispatch:board", "dispatch.reoptimized",
                {"trigger": trigger, "region": region, "affected": len(committed),
                 "solver": batch["solver"]})
    return {"trigger": trigger, "region": region, "affected": len(committed),
            "total_travel_min": batch["total_travel_min"], "solver": batch["solver"],
            "assignments": committed}
