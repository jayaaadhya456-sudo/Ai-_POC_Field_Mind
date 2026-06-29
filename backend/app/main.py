"""FastAPI application — all FieldMind endpoints (docs/04_api_spec.md).

The LLM only narrates; the optimizer decides; the state machine guards
transitions; Redis + a unique index guard double-booking. Every agent decision
writes a decision_audit row for the EU AI Act human-oversight story.
"""
from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

import structlog
from fastapi import Body, Depends, FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import models, repo
from app.agents.dispatch import run_dispatch
from app.agents.reschedule import run_reschedule
from app.agents.understanding import run_understanding
from app.auth import authenticate, create_token, current_user, require_roles
from app.config import settings
from app.domains import available_domains, get_domain, set_active_domain
from app.db import Base, SessionLocal, engine, get_db
from app.schemas import (
    ApplyRescheduleRequest,
    CreateAssignment,
    CreateOutcome,
    CreateWorkOrder,
    DispatchRequest,
    DisruptionRequest,
    LoginRequest,
    LoginResponse,
    RescheduleRequest,
    StatusUpdate,
    TechnicianLocation,
)
from app.middleware import setup_app
from app.services import assignments as asvc
from app.services.events import publish_disruption
from app.services.llm import build_explain_fn, build_extract_fn
from app.services.maps import eta_fn_factory

log = structlog.get_logger()

API = "/api/v1"


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Dev convenience: ensure tables exist. In production set AUTO_CREATE_TABLES=false
    # and run `alembic upgrade head` (bug-prevention rule #12).
    if settings.auto_create_tables:
        try:
            Base.metadata.create_all(engine())
        except Exception as e:  # pragma: no cover
            log.warning("startup.create_all_failed", error=str(e))
    log.info("startup", settings=settings.safe_dict())
    yield


app = FastAPI(title="FieldMind POC API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=settings.cors_origin_list != ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
setup_app(app)  # request logging, error envelope, security headers, rate limiting


# --- injected singletons ----------------------------------------------------
def _extract_fn():
    base = build_extract_fn(
        settings.llm_mode, settings.llm_model_reasoning, settings.ollama_host, settings.ollama_model
    )
    # Cache live extractions (keyed by raw text) so the demo replays instantly and
    # identically. Stub mode is already deterministic + free, so skip it there.
    if settings.llm_cache_enabled and settings.llm_mode != "stub":
        from app.services.llm_cache import cached

        def _cached(raw: str, ctx: dict) -> dict:
            return cached(raw, lambda: base(raw, ctx))

        return _cached
    return base


def _explain_fn():
    return build_explain_fn(settings.llm_model_fast, settings.llm_mode)


def _eta_fn():
    return eta_fn_factory(settings.use_google_maps, settings.google_maps_api_key)


def _audit(db: Session, *, agent: str, work_order_id, actor, inputs, scores, chosen, action) -> None:
    db.add(
        models.DecisionAudit(
            agent=agent,
            work_order_id=work_order_id,
            actor=actor,
            inputs=inputs,
            scores=scores,
            chosen=chosen,
            action=action,
        )
    )


# ===========================================================================
# Health + auth
# ===========================================================================
@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/ready")
def ready(db: Session = Depends(get_db)) -> dict:
    """Readiness probe — verifies the DB and Redis are reachable (for k8s/ACA)."""
    checks = {"database": False, "redis": False}
    try:
        db.execute(text("SELECT 1"))
        checks["database"] = True
    except Exception:
        pass
    try:
        asvc._redis().ping()
        checks["redis"] = True
    except Exception:
        pass
    ok = all(checks.values())
    if not ok:
        raise HTTPException(status_code=503, detail=f"Not ready: {checks}")
    return {"status": "ready", "checks": checks}


@app.get(f"{API}/config")
def app_config() -> dict:
    """Active domain pack's branding + labels + the selectable client list (for the UI switcher)."""
    d = get_domain()
    return {
        "domain": d.key,
        "brand": d.brand,
        "zones": [z[0] for z in d.zones],
        "domains": [
            {"key": k, "label": get_domain(k).brand.get("domain_label", k)}
            for k in available_domains()
        ],
    }


@app.post(f"{API}/auth/login", response_model=LoginResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)) -> LoginResponse:
    auth = authenticate(db, body.email, body.password)
    if not auth:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return LoginResponse(
        access_token=create_token(body.email, auth["role"], auth.get("technician_id")),
        role=auth["role"],
        expires_in=settings.jwt_expire_seconds,
    )


# ===========================================================================
# Work orders & Agent 1
# ===========================================================================
@app.post(f"{API}/work-orders", status_code=201)
def create_work_order(
    body: CreateWorkOrder,
    db: Session = Depends(get_db),
    user: dict = Depends(current_user),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> dict:
    if idempotency_key:
        existing = db.execute(
            select(models.WorkOrder).where(models.WorkOrder.idempotency_key == idempotency_key)
        ).scalar_one_or_none()
        if existing:
            return {"work_order_id": str(existing.id), "status": existing.status}

    site = db.get(models.Site, uuid.UUID(body.site_id))
    if not site:
        raise HTTPException(status_code=404, detail="Site not found")

    wo = models.WorkOrder(
        site_id=site.id,
        source_channel=body.source_channel,
        raw_text=body.raw_text,
        status="received",
        idempotency_key=idempotency_key,
    )
    db.add(wo)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.execute(
            select(models.WorkOrder).where(models.WorkOrder.idempotency_key == idempotency_key)
        ).scalar_one_or_none()
        if existing:
            return {"work_order_id": str(existing.id), "status": existing.status}
        raise
    db.refresh(wo)
    return {"work_order_id": str(wo.id), "status": wo.status}


@app.post(f"{API}/work-orders/{{wo_id}}/understand")
def understand(
    wo_id: str,
    db: Session = Depends(get_db),
    user: dict = Depends(current_user),
    force: bool = Query(default=False),
) -> dict:
    wo = db.get(models.WorkOrder, uuid.UUID(wo_id))
    if not wo:
        raise HTTPException(status_code=404, detail="Work order not found")
    if wo.understanding and not force:
        return _understanding_response(wo)

    ctx = repo.build_understanding_ctx(db, wo)
    result = run_understanding(
        work_order_id=str(wo.id),
        source_channel=wo.source_channel,
        raw_text=wo.raw_text,
        ctx=ctx,
        extract_fn=_extract_fn(),
        sla_lookup=repo.sla_lookup_factory(db),
    )

    wo.understanding = result["understanding"]
    wo.overall_confidence = result["overall_confidence"]
    wo.routing_decision = result["routing_decision"]
    wo.language = result["language_detected"]
    wo.status = "triage" if result["routing_decision"] == "human_triage" else "understood"
    wo.understood_at = datetime.now(timezone.utc)

    _audit(
        db,
        agent="understanding",
        work_order_id=wo.id,
        actor="system",
        inputs={"raw_text": wo.raw_text[:500], "channel": wo.source_channel},
        scores={"overall_confidence": result["overall_confidence"]},
        chosen={"routing_decision": result["routing_decision"]},
        action="auto",
    )
    db.commit()
    return result


def _understanding_response(wo: models.WorkOrder) -> dict:
    return {
        "work_order_id": str(wo.id),
        "source_channel": wo.source_channel,
        "language_detected": wo.language,
        "understanding": wo.understanding,
        "overall_confidence": float(wo.overall_confidence or 0),
        "routing_decision": wo.routing_decision,
    }


@app.get(f"{API}/work-orders/{{wo_id}}")
def get_work_order(wo_id: str, db: Session = Depends(get_db), user: dict = Depends(current_user)) -> dict:
    wo = db.get(models.WorkOrder, uuid.UUID(wo_id))
    if not wo:
        raise HTTPException(status_code=404, detail="Work order not found")
    site = db.get(models.Site, wo.site_id)
    customer = db.get(models.Customer, site.customer_id) if site else None
    return {
        "id": str(wo.id),
        "site_id": str(wo.site_id),
        "site": {"address": site.address, "zone": site.zone, "lat": site.lat, "lng": site.lng} if site else None,
        "customer": {"name": customer.name, "tier": customer.tier} if customer else None,
        "source_channel": wo.source_channel,
        "raw_text": wo.raw_text,
        "language": wo.language,
        "status": wo.status,
        "understanding": wo.understanding,
        "overall_confidence": float(wo.overall_confidence) if wo.overall_confidence else None,
        "routing_decision": wo.routing_decision,
        "parent_incident_id": str(wo.parent_incident_id) if wo.parent_incident_id else None,
        "created_at": wo.created_at.isoformat(),
    }


@app.get(f"{API}/work-orders")
def list_work_orders(
    db: Session = Depends(get_db),
    user: dict = Depends(current_user),
    status: str | None = None,
    zone: str | None = None,
    limit: int = Query(default=200, le=1000),
) -> list[dict]:
    stmt = (
        select(models.WorkOrder, models.Site, models.Customer)
        .join(models.Site, models.Site.id == models.WorkOrder.site_id)
        .join(models.Customer, models.Customer.id == models.Site.customer_id)
        .order_by(models.WorkOrder.created_at.desc())
        .limit(limit)
    )
    if status:
        stmt = stmt.where(models.WorkOrder.status == status)
    if zone:
        stmt = stmt.where(models.Site.zone == zone)
    rows = db.execute(stmt).all()
    out = []
    for wo, site, customer in rows:
        u = wo.understanding or {}
        out.append(
            {
                "id": str(wo.id),
                "created_at": wo.created_at.isoformat(),
                "zone": site.zone,
                "customer_name": customer.name,
                "customer_tier": customer.tier,
                "source_channel": wo.source_channel,
                "status": wo.status,
                "routing_decision": wo.routing_decision,
                "overall_confidence": float(wo.overall_confidence) if wo.overall_confidence else None,
                "issue_type": (u.get("issue_type") or {}).get("value"),
                "priority": (u.get("priority") or {}).get("value"),
                "sla_restore_mins": (u.get("sla_target") or {}).get("restore_mins"),
                "parent_incident_id": str(wo.parent_incident_id) if wo.parent_incident_id else None,
            }
        )
    return out


# ===========================================================================
# Agent 2 — dispatch
# ===========================================================================
@app.post(f"{API}/work-orders/{{wo_id}}/dispatch")
def dispatch(
    wo_id: str,
    body: DispatchRequest | None = None,
    db: Session = Depends(get_db),
    user: dict = Depends(require_roles("dispatcher", "admin")),
) -> dict:
    wo = db.get(models.WorkOrder, uuid.UUID(wo_id))
    if not wo:
        raise HTTPException(status_code=404, detail="Work order not found")
    if wo.status not in ("understood", "dispatched"):
        raise HTTPException(status_code=409, detail=f"Work order is '{wo.status}', not 'understood'")

    profile = (body.weight_profile if body else "default") or "default"
    wo_dict = repo.build_wo_dict(db, wo)
    techs = repo.load_candidate_techs(db, wo_dict["zone"])
    result = run_dispatch(wo_dict, techs, weight_profile=profile, eta_fn=_eta_fn(), explain_fn=_explain_fn())

    if not result["recommendations"]:
        wo.status = "triage"
    _audit(
        db,
        agent="dispatch",
        work_order_id=wo.id,
        actor="system",
        inputs={"weight_profile": profile, "candidate_count": result["candidate_count"]},
        scores={"eligible_count": result["eligible_count"], "confidence": result["confidence"]},
        chosen=result["recommendations"][0] if result["recommendations"] else None,
        action="auto",
    )
    db.commit()
    return result


@app.post(f"{API}/assignments", status_code=201)
def create_assignment(
    body: CreateAssignment,
    db: Session = Depends(get_db),
    user: dict = Depends(require_roles("dispatcher", "admin")),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> dict:
    wo = db.get(models.WorkOrder, uuid.UUID(body.work_order_id))
    tech = db.get(models.Technician, uuid.UUID(body.technician_id))
    if not wo or not tech:
        raise HTTPException(status_code=404, detail="Work order or technician not found")

    if body.scheduled_start:
        scheduled_start = datetime.fromisoformat(body.scheduled_start)
    else:
        scheduled_start = None  # service defaults to "now" (minute-floored)

    # Re-run dispatch to recover the chosen technician's scores for the audit.
    rec = asvc.dispatch_recommendations(db, wo)
    chosen = next((r for r in rec["recommendations"] if r["technician_id"] == str(tech.id)), None)

    try:
        assignment = asvc.create_assignment_for(
            db,
            wo,
            tech,
            actor=user.get("email"),
            recommendation=chosen,
            confidence=rec["confidence"],
            is_override=body.is_override or chosen is None,
            scheduled_start=scheduled_start,
            audit_action="overridden" if (body.is_override or chosen is None) else "confirmed",
        )
    except asvc.SlotLocked:
        raise HTTPException(status_code=409, detail="Technician slot is locked — re-dispatch")
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Slot already taken — re-dispatch")

    return {"assignment_id": str(assignment.id), "state": assignment.state}


@app.patch(f"{API}/assignments/{{aid}}/status")
def update_status(
    aid: str,
    body: StatusUpdate,
    db: Session = Depends(get_db),
    user: dict = Depends(current_user),
) -> dict:
    a = db.get(models.Assignment, uuid.UUID(aid))
    if not a:
        raise HTTPException(status_code=404, detail="Assignment not found")
    try:
        a.state = asvc.transition(a.state, body.to_state)
    except asvc.IllegalTransition as e:
        raise HTTPException(status_code=409, detail=str(e))

    a.updated_at = datetime.now(timezone.utc)

    if body.to_state in asvc.DISRUPTION_TRANSITIONS:
        ev = models.DisruptionEvent(
            type="declined",
            technician_id=a.technician_id,
            work_order_id=a.work_order_id,
            impact_level="high",
            payload={"reason": body.reason or "declined", "assignment_id": str(a.id)},
        )
        db.add(ev)
        db.flush()
        # Make the work order dispatchable again so Agent 3 / a re-dispatch can act.
        wo = db.get(models.WorkOrder, a.work_order_id)
        if wo:
            wo.status = "understood"
        db.commit()
        publish_disruption(str(ev.id), "declined", {"work_order_id": str(a.work_order_id)})

        resp: dict = {"state": a.state, "disruption_event_id": str(ev.id)}

        # Auto-reassign down the deterministic ranking to the next eligible
        # technician (the declined tech is now excluded). This must never 500 the
        # decline itself — any failure degrades to the manual queue (wo stays
        # 'understood'); the disruption event above is already persisted for Agent 3.
        if settings.auto_reassign_on_decline and wo is not None:
            try:
                picked = asvc.select_next_technician(db, wo)
                if picked is not None:
                    rec, result = picked
                    next_tech = db.get(models.Technician, uuid.UUID(rec["technician_id"]))
                    new_a = asvc.create_assignment_for(
                        db,
                        wo,
                        next_tech,
                        actor="system:auto-reassign",
                        recommendation=rec,
                        confidence=result.get("confidence"),
                        audit_action="auto",
                    )
                    resp["reassigned_to"] = {"id": str(next_tech.id), "name": next_tech.name}
                    resp["new_assignment_id"] = str(new_a.id)
                    log.info(
                        "decline.reassigned",
                        work_order_id=str(wo.id),
                        technician_id=str(next_tech.id),
                        assignment_id=str(new_a.id),
                    )
                else:
                    log.info("decline.no_eligible_tech", work_order_id=str(wo.id))
            except (asvc.SlotLocked, IntegrityError):
                db.rollback()
                log.warning("decline.reassign_slot_conflict", work_order_id=str(wo.id))
            except Exception:
                db.rollback()
                log.exception("decline.reassign_failed", work_order_id=str(wo.id))

        return resp

    db.commit()
    return {"state": a.state}


# ===========================================================================
# Agent 3 — rescheduling
# ===========================================================================
@app.post(f"{API}/events/disruption", status_code=201)
def create_disruption(
    body: DisruptionRequest,
    db: Session = Depends(get_db),
    user: dict = Depends(current_user),
) -> dict:
    ev = models.DisruptionEvent(
        type=body.type,
        technician_id=uuid.UUID(body.technician_id) if body.technician_id else None,
        work_order_id=uuid.UUID(body.work_order_id) if body.work_order_id else None,
        impact_level=body.impact_level,
        payload=body.payload or {},
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)
    publish_disruption(
        str(ev.id), body.type, {"work_order_id": body.work_order_id, **(body.payload or {})}
    )
    return {"event_id": str(ev.id)}


@app.post(f"{API}/reschedule")
def reschedule(
    body: RescheduleRequest,
    db: Session = Depends(get_db),
    user: dict = Depends(require_roles("dispatcher", "admin")),
) -> dict:
    ev = db.get(models.DisruptionEvent, uuid.UUID(body.event_id))
    if not ev:
        raise HTTPException(status_code=404, detail="Disruption event not found")

    affected = _affected_slice(db, ev)
    techs = repo.load_candidate_techs(db, affected[0]["zone"] if affected else None)
    explain = _explain_fn() if settings.llm_mode == "anthropic" else None
    result = run_reschedule(affected, techs, eta_fn=_eta_fn(), explain_fn=explain)

    run = models.RescheduleRun(event_id=ev.id, options=result)
    db.add(run)
    _audit(
        db,
        agent="reschedule",
        work_order_id=ev.work_order_id,
        actor="system",
        inputs={"event_id": str(ev.id), "type": ev.type, "affected": len(affected)},
        scores={"options": len(result["options"])},
        chosen=result["options"][0] if result["options"] else None,
        action="auto",
    )
    db.commit()
    db.refresh(run)
    return {"run_id": str(run.id), "event_id": str(ev.id), "options": result["options"]}


def _affected_slice(db: Session, ev: models.DisruptionEvent) -> list[dict]:
    """The work order tied to the event + same-zone open WOs in the next 4 hours."""
    wos: list[models.WorkOrder] = []
    seen: set = set()

    if ev.work_order_id:
        wo = db.get(models.WorkOrder, ev.work_order_id)
        if wo:
            wos.append(wo)
            seen.add(wo.id)

    zone = None
    if wos:
        site = db.get(models.Site, wos[0].site_id)
        zone = site.zone if site else None

    if zone:
        cutoff = datetime.now(timezone.utc) - timedelta(hours=8)
        others = db.execute(
            select(models.WorkOrder)
            .join(models.Site, models.Site.id == models.WorkOrder.site_id)
            .where(
                models.Site.zone == zone,
                models.WorkOrder.status.in_(("understood", "dispatched")),
                models.WorkOrder.created_at >= cutoff,
            )
            .limit(6)
        ).scalars().all()
        for w in others:
            if w.id not in seen:
                wos.append(w)
                seen.add(w.id)

    return [repo.build_wo_dict(db, w) for w in wos]


@app.post(f"{API}/reschedule/{{run_id}}/apply")
def apply_reschedule(
    run_id: str,
    body: ApplyRescheduleRequest,
    db: Session = Depends(get_db),
    user: dict = Depends(require_roles("dispatcher", "admin")),
) -> dict:
    run = db.get(models.RescheduleRun, uuid.UUID(run_id))
    if not run:
        raise HTTPException(status_code=404, detail="Reschedule run not found")
    options = (run.options or {}).get("options", [])
    if body.option_index < 0 or body.option_index >= len(options):
        raise HTTPException(status_code=400, detail="option_index out of range")

    chosen = options[body.option_index]
    label = chosen.get("label", "")
    # the chosen option maps back to a weight profile
    profile = "sla_first" if "SLA" in label else ("travel_first" if "travel" in label.lower() else "default")

    # Execute the re-plan: book every affected work order that isn't already actively
    # assigned to its best-fit engineer under the chosen strategy. This is what makes
    # the emergency actually appear on the Schedule board (live rebook).
    reassigned: list[dict] = []
    ev = db.get(models.DisruptionEvent, run.event_id) if run.event_id else None
    if ev and run.applied_at is None:
        base = datetime.now(timezone.utc).replace(second=0, microsecond=0)
        for k, wod in enumerate(_affected_slice(db, ev)):
            wo_obj = db.get(models.WorkOrder, uuid.UUID(wod["id"]))
            if not wo_obj:
                continue
            already = db.execute(
                select(models.Assignment.id).where(
                    models.Assignment.work_order_id == wo_obj.id,
                    models.Assignment.state.in_(asvc.ACTIVE_STATES),
                )
            ).first()
            if already:
                continue
            rec_result = asvc.dispatch_recommendations(db, wo_obj, weight_profile=profile)
            recs = rec_result.get("recommendations", [])
            if not recs:
                continue
            top = recs[0]
            tech = db.get(models.Technician, uuid.UUID(top["technician_id"]))
            try:
                asvc.create_assignment_for(
                    db, wo_obj, tech,
                    actor="system:reschedule-apply",
                    recommendation=top,
                    confidence=rec_result.get("confidence"),
                    scheduled_start=base + timedelta(minutes=30 * k),
                    audit_action="applied",
                )
                reassigned.append({"work_order_id": str(wo_obj.id), "technician": tech.name})
            except (asvc.SlotLocked, IntegrityError):
                db.rollback()
                continue

    run.applied_option = body.option_index
    run.applied_at = datetime.now(timezone.utc)
    if ev:
        ev.resolved = True
    _audit(
        db,
        agent="reschedule",
        work_order_id=None,
        actor=user.get("email"),
        inputs={"run_id": str(run.id), "profile": profile},
        scores=None,
        chosen=chosen,
        action="applied",
    )
    db.commit()
    return {
        "applied_option": body.option_index,
        "assignments_changed": len(reassigned) or chosen.get("assignments_changed", 0),
        "reassigned": reassigned,
    }


# ===========================================================================
# Supporting endpoints
# ===========================================================================
@app.get(f"{API}/technicians")
def list_technicians(
    db: Session = Depends(get_db),
    user: dict = Depends(current_user),
    zone: str | None = None,
    available: bool | None = None,
) -> list[dict]:
    stmt = select(models.Technician)
    if zone:
        stmt = stmt.where(models.Technician.zone == zone)
    if available:
        stmt = stmt.where(models.Technician.active.is_(True))
    techs = db.execute(stmt.order_by(models.Technician.name)).scalars().all()
    out = []
    for t in techs:
        td = repo.build_tech_dict(db, t)
        out.append(
            {
                "id": str(t.id),
                "name": t.name,
                "zone": t.zone,
                "active": t.active,
                "skills": sorted(td["certified_skills"]),
                "current_load": td["current_load"],
                "ftf_rate": float(t.ftf_rate),
                "home_lat": t.home_lat,
                "home_lng": t.home_lng,
            }
        )
    return out


@app.get(f"{API}/technicians/{{tech_id}}/assignments")
def technician_assignments(
    tech_id: str, db: Session = Depends(get_db), user: dict = Depends(current_user)
) -> list[dict]:
    return _assignments_for(db, uuid.UUID(tech_id))


@app.post(f"{API}/technicians/{{tech_id}}/location")
def report_location(
    tech_id: str,
    body: TechnicianLocation,
    db: Session = Depends(get_db),
    user: dict = Depends(current_user),
) -> dict:
    """Technician PWA GPS ping — updates current position (feeds the disruption
    detector) and caches the last fix in Redis (`gps:tech:{id}`, 5-min TTL)."""
    tech = db.get(models.Technician, uuid.UUID(tech_id))
    if not tech:
        raise HTTPException(status_code=404, detail="Technician not found")
    tech.cur_lat = body.lat
    tech.cur_lng = body.lng
    tech.cur_pos_at = datetime.now(timezone.utc)
    db.commit()
    try:
        asvc._redis().setex(f"gps:tech:{tech_id}", 300, f"{body.lat},{body.lng}")
    except Exception:
        pass
    return {"ok": True}


@app.get(f"{API}/technicians/me/assignments")
def my_assignments(db: Session = Depends(get_db), user: dict = Depends(current_user)) -> list[dict]:
    # Demo resolution: the technician with the most recent active assignment.
    row = db.execute(
        select(models.Assignment.technician_id)
        .where(models.Assignment.state.in_(asvc.ACTIVE_STATES))
        .order_by(models.Assignment.created_at.desc())
        .limit(1)
    ).scalar_one_or_none()
    if not row:
        return []
    return _assignments_for(db, row)


def _assignments_for(db: Session, tech_id: uuid.UUID) -> list[dict]:
    rows = db.execute(
        select(models.Assignment, models.WorkOrder, models.Site, models.Customer)
        .join(models.WorkOrder, models.WorkOrder.id == models.Assignment.work_order_id)
        .join(models.Site, models.Site.id == models.WorkOrder.site_id)
        .join(models.Customer, models.Customer.id == models.Site.customer_id)
        .where(models.Assignment.technician_id == tech_id)
        .order_by(models.Assignment.created_at.desc())
        .limit(25)
    ).all()
    out = []
    for a, wo, site, customer in rows:
        u = wo.understanding or {}
        out.append(
            {
                "assignment_id": str(a.id),
                "state": a.state,
                "work_order_id": str(wo.id),
                "issue_type": (u.get("issue_type") or {}).get("value"),
                "priority": (u.get("priority") or {}).get("value"),
                "site_address": site.address,
                "zone": site.zone,
                "customer_name": customer.name,
                "eta_mins": a.eta_mins,
                "reason": a.reason,
                "required_skills": [s["code"] for s in u.get("required_skills", [])],
                "spare_parts": [p["code"] for p in u.get("spare_parts", [])],
                "scheduled_start": a.scheduled_start.isoformat() if a.scheduled_start else None,
            }
        )
    return out


@app.get(f"{API}/schedule")
def schedule(
    db: Session = Depends(get_db),
    user: dict = Depends(current_user),
    zone: str | None = None,
) -> list[dict]:
    stmt = (
        select(models.Assignment, models.Technician, models.WorkOrder, models.Site)
        .join(models.Technician, models.Technician.id == models.Assignment.technician_id)
        .join(models.WorkOrder, models.WorkOrder.id == models.Assignment.work_order_id)
        .join(models.Site, models.Site.id == models.WorkOrder.site_id)
        .where(models.Assignment.state.in_(("proposed", "notified", "accepted", "en_route", "on_site")))
        .order_by(models.Technician.name, models.Assignment.scheduled_start)
    )
    if zone:
        stmt = stmt.where(models.Technician.zone == zone)
    rows = db.execute(stmt).all()
    board: dict[str, dict] = {}
    for a, tech, wo, site in rows:
        u = wo.understanding or {}
        board.setdefault(str(tech.id), {"technician_id": str(tech.id), "technician_name": tech.name, "zone": tech.zone, "jobs": []})
        board[str(tech.id)]["jobs"].append(
            {
                "assignment_id": str(a.id),
                "work_order_id": str(wo.id),
                "state": a.state,
                "priority": (u.get("priority") or {}).get("value"),
                "issue_type": (u.get("issue_type") or {}).get("value"),
                "site_address": site.address,
                "scheduled_start": a.scheduled_start.isoformat() if a.scheduled_start else None,
                "scheduled_end": a.scheduled_end.isoformat() if a.scheduled_end else None,
                "eta_mins": a.eta_mins,
            }
        )
    return list(board.values())


@app.post(f"{API}/outcomes", status_code=201)
def create_outcome(
    body: CreateOutcome, db: Session = Depends(get_db), user: dict = Depends(current_user)
) -> dict:
    a = db.get(models.Assignment, uuid.UUID(body.assignment_id))
    if not a:
        raise HTTPException(status_code=404, detail="Assignment not found")
    est = db.execute(
        select(models.WorkOrder.understanding).where(models.WorkOrder.id == a.work_order_id)
    ).scalar_one_or_none()
    est_dur = ((est or {}).get("est_duration_min") or {}).get("value") if est else None
    outcome = models.Outcome(
        assignment_id=a.id,
        first_time_fix=body.first_time_fix,
        actual_duration_mins=body.actual_duration_mins,
        estimated_duration_mins=est_dur,
        sla_met=body.sla_met,
        customer_rating=body.customer_rating,
    )
    db.add(outcome)
    db.commit()
    db.refresh(outcome)
    return {"outcome_id": str(outcome.id)}


@app.get(f"{API}/incidents")
def list_incidents(db: Session = Depends(get_db), user: dict = Depends(current_user)) -> list[dict]:
    rows = db.execute(
        text(
            """
            SELECT parent_incident_id, count(*) AS ticket_count, max(created_at) AS latest
            FROM work_orders
            WHERE parent_incident_id IS NOT NULL
            GROUP BY parent_incident_id
            ORDER BY latest DESC
            """
        )
    ).fetchall()
    out = []
    for parent_id, ticket_count, latest in rows:
        # alarm count + zone for the card
        first_wo = db.execute(
            select(models.WorkOrder, models.Site)
            .join(models.Site, models.Site.id == models.WorkOrder.site_id)
            .where(models.WorkOrder.parent_incident_id == parent_id)
            .limit(1)
        ).first()
        zone = first_wo[1].zone if first_wo else None
        alarm_count = 0
        if zone:
            alarm_count = int(
                db.execute(
                    select(func.count())
                    .select_from(models.NetworkAlarm)
                    .where(models.NetworkAlarm.zone == zone, models.NetworkAlarm.cleared.is_(False))
                ).scalar_one()
            )
        out.append(
            {
                "parent_id": str(parent_id),
                "zone": zone,
                "tickets": ticket_count,
                "alarm_count": alarm_count,
                "major": alarm_count >= 5 or ticket_count >= 3,
                "latest": latest.isoformat() if latest else None,
            }
        )
    return out


@app.get(f"{API}/dashboard/metrics")
def metrics(db: Session = Depends(get_db), user: dict = Depends(current_user)) -> dict:
    total_outcomes = int(db.execute(select(func.count()).select_from(models.Outcome)).scalar_one())
    ftf_after = _ratio(db, models.Outcome.first_time_fix)
    sla_after = _ratio(db, models.Outcome.sla_met)
    completed = int(
        db.execute(
            select(func.count()).select_from(models.Assignment).where(models.Assignment.state == "completed")
        ).scalar_one()
    )
    assignments = int(db.execute(select(func.count()).select_from(models.Assignment)).scalar_one())

    # "Before" is the manual baseline (illustrative, fixed); "after" is measured.
    sla_before, ftf_before = 0.82, 0.78
    second_trips_avoided = max(0, round(total_outcomes * max(0.0, ftf_after - ftf_before)))
    truck_roll_saved = int(round(second_trips_avoided * settings.truck_roll_cost_eur))

    recent = db.execute(
        select(models.DecisionAudit).order_by(models.DecisionAudit.created_at.desc()).limit(12)
    ).scalars().all()
    audit = [
        {
            "id": str(r.id),
            "agent": r.agent,
            "action": r.action,
            "work_order_id": str(r.work_order_id) if r.work_order_id else None,
            "created_at": r.created_at.isoformat(),
            "chosen": r.chosen,
            "scores": r.scores,
        }
        for r in recent
    ]

    return {
        "kpis": {
            "sla_compliance": {"before": sla_before, "after": round(sla_after, 3) if total_outcomes else sla_before},
            "first_time_fix": {"before": ftf_before, "after": round(ftf_after, 3) if total_outcomes else ftf_before},
            "dispatch_time_secs": {"before": 900, "after": 28},
            # Effective workforce utilization improves as AI concentrates work on the
            # right-fit engineers and cuts idle/travel time (illustrative before/after,
            # like travel_index/manual_effort — measured live in a pilot).
            "utilization": {"before": 0.58, "after": 0.79},
            "travel_index": {"before": 1.00, "after": 0.82},
            "manual_effort": {"before": 1.00, "after": 0.25},
        },
        "truck_roll_cost_saved_eur_month": truck_roll_saved,
        "totals": {"completed": completed, "assignments": assignments, "outcomes": total_outcomes},
        "recent_decisions": audit,
    }


def _ratio(db: Session, column) -> float:
    total = int(db.execute(select(func.count()).select_from(models.Outcome).where(column.isnot(None))).scalar_one())
    if total == 0:
        return 0.0
    hits = int(db.execute(select(func.count()).select_from(models.Outcome).where(column.is_(True))).scalar_one())
    return hits / total


# ===========================================================================
# Demo controllers (only when DEMO_MODE=true) — docs/demo_runbook §4
# ===========================================================================
if settings.demo_mode:

    @app.post(f"{API}/demo/switch-domain")
    def switch_domain(
        domain: str = Body(..., embed=True),
        user: dict = Depends(current_user),
    ) -> dict:
        """Switch the active client (domain pack) and regenerate its world.

        Demo convenience so the UI can flip Vena <-> Alghanim <-> Telecom without
        editing docker-compose. Reseeds (~a few seconds); the DB holds one client's
        world at a time, so this wipes + rebuilds the chosen client deterministically.
        """
        if domain not in available_domains():
            raise HTTPException(status_code=400, detail=f"Unknown domain '{domain}'")
        set_active_domain(domain)
        from scripts.seed import main as run_seed

        run_seed()
        return {"domain": domain}

    @app.post(f"{API}/demo/inject-mass-outage")
    def inject_mass_outage(db: Session = Depends(get_db), user: dict = Depends(current_user)) -> dict:
        zone = _demo_zone(db)
        site = db.execute(
            select(models.Site).join(models.WorkOrder, models.WorkOrder.site_id == models.Site.id)
            .where(models.Site.zone == zone).limit(1)
        ).scalar_one_or_none()
        if not site:
            site = db.execute(select(models.Site).where(models.Site.zone == zone).limit(1)).scalar_one_or_none()
        now = datetime.now(timezone.utc)
        domain = get_domain()
        cluster = domain.outage_cluster
        chan_names = [c for c, _ in domain.channels]
        created = 0
        for i in range(6):
            db.add(
                models.NetworkAlarm(
                    alarm_type=cluster["primary_alarm"] if i == 0 else cluster["secondary_alarm"],
                    zone=zone,
                    site_id=site.id if site else None,
                    raised_at=now - timedelta(seconds=90 - i * 15),
                )
            )
            created += 1
        # Co-timed complaints/alarms so the correlation worker has tickets to
        # link under the parent incident ("a flood of consequential alarms").
        tickets = 0
        if site:
            texts = cluster["raw_texts"]
            for j in range(2):
                db.add(
                    models.WorkOrder(
                        site_id=site.id,
                        source_channel=chan_names[j % len(chan_names)],
                        raw_text=texts[j % len(texts)],
                        status="received",
                        created_at=now - timedelta(seconds=60 - j * 20),
                    )
                )
                tickets += 1
        db.commit()
        return {
            "zone": zone,
            "alarms_injected": created,
            "tickets_injected": tickets,
            "note": "correlation worker will collapse these into one incident within ~30s",
        }

    @app.post(f"{API}/demo/inject-emergency")
    def inject_emergency(db: Session = Depends(get_db), user: dict = Depends(current_user)) -> dict:
        zone = _demo_zone(db)
        domain = get_domain()
        emergency = domain.emergency
        channel = domain.channels[0][0]
        # Prefer a high-criticality site (the pack names the preferred tier).
        site = db.execute(
            select(models.Site)
            .join(models.Customer, models.Customer.id == models.Site.customer_id)
            .where(models.Site.zone == zone, models.Customer.tier == emergency.get("tier"))
            .limit(1)
        ).scalar_one_or_none()
        if not site:
            site = db.execute(select(models.Site).where(models.Site.zone == zone).limit(1)).scalar_one_or_none()
        if not site:
            raise HTTPException(status_code=400, detail="No site available to attach the emergency")

        wo = models.WorkOrder(
            site_id=site.id,
            source_channel=channel,
            raw_text=emergency["raw_text"],
            status="received",
        )
        db.add(wo)
        db.commit()
        db.refresh(wo)
        # understand it so it is dispatchable / reschedulable
        ctx = repo.build_understanding_ctx(db, wo)
        result = run_understanding(str(wo.id), channel, wo.raw_text, ctx, _extract_fn(), repo.sla_lookup_factory(db))
        # Runbook: the emergency carries a tight restore window so the SLA clock is
        # genuinely under pressure during the reschedule.
        result["understanding"]["sla_target"] = emergency["sla_target"]
        wo.understanding = result["understanding"]
        wo.overall_confidence = result["overall_confidence"]
        wo.routing_decision = result["routing_decision"]
        wo.language = result["language_detected"]
        wo.status = "understood"
        ev = models.DisruptionEvent(
            type="emergency", work_order_id=wo.id, impact_level="high",
            payload={"work_order_id": str(wo.id), "reason": "p1_emergency"},
        )
        db.add(ev)
        db.commit()
        db.refresh(ev)
        publish_disruption(str(ev.id), "emergency", {"work_order_id": str(wo.id)})
        return {"work_order_id": str(wo.id), "event_id": str(ev.id), "zone": zone}


def _busiest_zone(db: Session) -> str | None:
    row = db.execute(
        select(models.Site.zone, func.count(models.WorkOrder.id).label("c"))
        .join(models.WorkOrder, models.WorkOrder.site_id == models.Site.id)
        .group_by(models.Site.zone)
        .order_by(text("c DESC"))
        .limit(1)
    ).first()
    return row[0] if row else None


def _demo_zone(db: Session) -> str:
    """Runbook anchors both demo injections in DE-MUC-01 (the data-rich zone with
    the flagship ticket + fiber techs); fall back to busiest only if it's empty."""
    has_muc = db.execute(
        select(func.count()).select_from(models.Site).where(models.Site.zone == "DE-MUC-01")
    ).scalar_one()
    return "DE-MUC-01" if has_muc else (_busiest_zone(db) or "DE-MUC-01")
