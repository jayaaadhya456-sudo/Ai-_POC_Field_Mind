"""Assignment state machine + slot locking (docs/03 §4, bug-prevention rules #5, #8).

All state transitions go through `transition()` — routers never mutate `.state`
directly. Illegal transitions raise `IllegalTransition` (the API maps it to 409).
`declined` / `no_ack` are the transitions that publish a disruption event.
"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

import redis
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models, repo
from app.agents.dispatch import run_dispatch
from app.config import settings
from app.services.llm import build_explain_fn
from app.services.maps import eta_fn_factory

# proposed -> notified -> accepted -> en_route -> on_site -> completed
# any active state -> cancelled; notified/proposed -> declined / no_ack
TRANSITIONS: dict[str, set[str]] = {
    "proposed": {"notified", "cancelled", "declined"},
    "notified": {"accepted", "declined", "no_ack", "cancelled"},
    "accepted": {"en_route", "cancelled", "declined"},
    "en_route": {"on_site", "cancelled"},
    "on_site": {"completed", "cancelled"},
    "completed": set(),
    "declined": set(),
    "no_ack": set(),
    "cancelled": set(),
}

# Transitions that emit a disruption event for Agent 3.
DISRUPTION_TRANSITIONS = {"declined", "no_ack"}

# States in which a technician occupies a slot (used by board / load queries).
ACTIVE_STATES = ("proposed", "notified", "accepted", "en_route", "on_site")


class IllegalTransition(Exception):
    def __init__(self, frm: str, to: str) -> None:
        super().__init__(f"Illegal transition {frm} -> {to}")
        self.frm = frm
        self.to = to


def can_transition(frm: str, to: str) -> bool:
    return to in TRANSITIONS.get(frm, set())


def transition(current: str, to: str) -> str:
    """Return the new state or raise IllegalTransition. Pure — no DB here."""
    if not can_transition(current, to):
        raise IllegalTransition(current, to)
    return to


# --- Slot locking -----------------------------------------------------------
_redis_client: redis.Redis | None = None


def _redis() -> redis.Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = redis.from_url(settings.redis_url, decode_responses=True)
    return _redis_client


@contextmanager
def slot_lock(technician_id: str, ttl_seconds: int = 30):
    """Acquire `lock:tech:{id}`. Raises SlotLocked if already held.

    Belt-and-braces with the `uq_active_slot` unique index: the lock stops the
    race window, the index is the hard guarantee.
    """
    key = f"lock:tech:{technician_id}"
    acquired = _redis().set(key, "1", nx=True, ex=ttl_seconds)
    if not acquired:
        raise SlotLocked(technician_id)
    try:
        yield
    finally:
        try:
            _redis().delete(key)
        except Exception:
            pass


class SlotLocked(Exception):
    def __init__(self, technician_id: str) -> None:
        super().__init__(f"Slot lock held for technician {technician_id}")
        self.technician_id = technician_id


# --- Dispatch + assignment creation (shared by the endpoint and auto-reassign) --
# Terminal states that mean "this technician already turned the job down / lost it":
# such a technician is skipped when walking down the ranking on a re-dispatch.
TRIED_STATES = ("declined", "no_ack", "cancelled")


def dispatch_recommendations(
    db: Session, wo: models.WorkOrder, weight_profile: str = "default"
) -> dict:
    """Run the deterministic dispatcher for `wo` and return the full result.

    Single place that wires the DB rows into the pure `run_dispatch` agent with the
    configured ETA / explain functions — reused by `POST /assignments` and by
    `select_next_technician` so both see the identical ranking.
    """
    wo_dict = repo.build_wo_dict(db, wo)
    techs = repo.load_candidate_techs(db, wo_dict["zone"])
    eta_fn = eta_fn_factory(settings.use_google_maps, settings.google_maps_api_key)
    explain_fn = build_explain_fn(settings.llm_model_fast, settings.llm_mode)
    return run_dispatch(
        wo_dict, techs, weight_profile=weight_profile, eta_fn=eta_fn, explain_fn=explain_fn
    )


def select_next_technician(db: Session, wo: models.WorkOrder) -> tuple[dict, dict] | None:
    """Next-best eligible technician down the deterministic ranking.

    Excludes every technician who has already declined / no-acked / been cancelled
    off this work order (feasibility does not track prior declines, so we filter
    them here). Returns `(recommendation, full_dispatch_result)` or `None` when no
    eligible technician remains.
    """
    excluded = {
        str(tid)
        for (tid,) in db.execute(
            select(models.Assignment.technician_id).where(
                models.Assignment.work_order_id == wo.id,
                models.Assignment.state.in_(TRIED_STATES),
            )
        ).all()
    }
    result = dispatch_recommendations(db, wo)
    for rec in result.get("recommendations", []):
        if rec["technician_id"] not in excluded:
            return rec, result
    return None


def create_assignment_for(
    db: Session,
    wo: models.WorkOrder,
    tech: models.Technician,
    *,
    actor: str | None,
    recommendation: dict | None,
    confidence: float | None,
    est_duration_min: int | None = None,
    is_override: bool = False,
    scheduled_start: datetime | None = None,
    audit_action: str = "confirmed",
) -> models.Assignment:
    """Create an assignment for `tech`, advance it to `notified`, and audit it.

    Reuses `slot_lock` + the `uq_active_slot` partial unique index as the double
    booking guard. Raises `SlotLocked` (lock held) or sqlalchemy `IntegrityError`
    (slot already taken) — the caller maps these to a 409 or to a fallback.
    Commits on success and returns the refreshed assignment in state `notified`.
    """
    if scheduled_start is None:
        scheduled_start = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    if est_duration_min is None:
        est_duration_min = repo.build_wo_dict(db, wo).get("est_duration_min", 90)
    rec = recommendation
    with slot_lock(str(tech.id)):
        assignment = models.Assignment(
            work_order_id=wo.id,
            technician_id=tech.id,
            state="proposed",
            scheduled_start=scheduled_start,
            scheduled_end=scheduled_start + timedelta(minutes=est_duration_min),
            eta_mins=rec["eta_mins"] if rec else None,
            dispatch_score=rec["dispatch_score"] if rec else None,
            confidence=confidence,
            reason=rec["reason"] if rec else "Manual override",
            is_override=is_override or rec is None,
        )
        db.add(assignment)
        wo.status = "dispatched"
        db.add(
            models.DecisionAudit(
                agent="dispatch",
                work_order_id=wo.id,
                actor=actor,
                inputs={"technician_id": str(tech.id)},
                scores=rec["sub_scores"] if rec else None,
                chosen=rec,
                action=audit_action,
            )
        )
        db.commit()
        db.refresh(assignment)
    # notify the technician (separate commit, after the slot lock is released)
    assignment.state = "notified"
    db.commit()
    return assignment
