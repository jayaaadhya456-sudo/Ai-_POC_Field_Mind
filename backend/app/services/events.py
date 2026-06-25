"""Disruption event publishing (docs/workers_build §2.3).

Called from main.py when a disruption is detected inline (e.g. during
PATCH /assignments/{id}/status -> declined). The disruption worker subscribes to
the same channel. Redis pub/sub is the POC event bus; production swaps it for a
durable bus (Service Bus / Kafka) without changing this contract.
"""
from __future__ import annotations

import json

import redis

from app.config import settings

CHANNEL = "events:disruption"
_client: redis.Redis | None = None


def _redis() -> redis.Redis:
    global _client
    if _client is None:
        _client = redis.from_url(settings.redis_url, decode_responses=True)
    return _client


def publish_disruption(event_id: str, type_: str, payload: dict) -> int:
    """Publish a disruption event. Returns the number of subscribers reached.

    Never raises into the request path — a missing Redis must not 500 a status
    update; the worker can also pick the event up from the DB row.
    """
    msg = json.dumps({"event_id": event_id, "type": type_, "payload": payload})
    try:
        return _redis().publish(CHANNEL, msg)
    except Exception:
        return 0
