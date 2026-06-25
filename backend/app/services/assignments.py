"""Assignment state machine + slot locking (docs/03 §4, bug-prevention rules #5, #8).

All state transitions go through `transition()` — routers never mutate `.state`
directly. Illegal transitions raise `IllegalTransition` (the API maps it to 409).
`declined` / `no_ack` are the transitions that publish a disruption event.
"""
from __future__ import annotations

from contextlib import contextmanager

import redis

from app.config import settings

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
