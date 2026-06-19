"""Notification service (FR-10.x, FR-11.6).

Generates friendly, AI-written customer/technician/manager messages and "delivers" them over
simulated channels (sms/email/whatsapp/app/push), persisting each to `notifications` and
fanning out over the WebSocket so the console's notification panel updates live. Swap the
`_deliver` stub for Twilio/SendGrid/WhatsApp to make delivery real.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from .. import models as m
from ..config import settings
from ..realtime import hub
from ..timeutil import aware

try:
    import anthropic  # type: ignore
    _ANTHROPIC = True
except Exception:  # pragma: no cover
    _ANTHROPIC = False


def _fmt(dt) -> str:
    dt = aware(dt)
    return dt.strftime("%I:%M %p").lstrip("0") if dt else "shortly"


def _llm_message(kind: str, facts: dict) -> str | None:
    if not (settings.llm_enabled and _ANTHROPIC):
        return None
    try:
        client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        system = ("Write a single friendly, concise customer SMS (max 240 chars) for a field-service "
                  f"update of type '{kind}'. Use ONLY the facts provided. No placeholders.")
        resp = client.messages.create(model=settings.classify_model, max_tokens=160, temperature=0.4,
                                      system=system, messages=[{"role": "user", "content": json.dumps(facts)}])
        return resp.content[0].text.strip()
    except Exception:
        return None


def _compose(kind: str, facts: dict) -> str:
    llm = _llm_message(kind, facts)
    if llm:
        return llm
    name = facts.get("tech_name", "your technician")
    eta = facts.get("eta")
    if kind == "confirmation":
        return (f"Your request is confirmed. {name} is assigned and will arrive around "
                f"{_fmt(eta)}. Track live in the app.")
    if kind == "eta":
        return f"{name} is on the way — ETA {_fmt(eta)}. You can track them live in the app."
    if kind == "delay":
        return (f"Quick update: due to {facts.get('reason','traffic')}, your visit is now expected "
                f"around {_fmt(eta)}. Sorry for the wait — we'll keep you posted.")
    if kind == "emergency":
        return ("We've received your emergency report and dispatched the nearest certified responder "
                "immediately. Please follow any safety instructions provided.")
    if kind == "feedback":
        return "Your service is complete. How did we do? Tap to rate your visit."
    return facts.get("text", "Update on your service request.")


def _deliver(channel: str, body: str) -> str:
    # POC: simulated delivery. Replace with Twilio/SendGrid/WhatsApp clients.
    return "sent"


def notify(db: Session, kind: str, *, work_order: m.WorkOrder | None = None,
           recipient_type: str = "customer", recipient_id: str = "", recipient_name: str = "",
           channel: str | None = None, facts: dict | None = None, subject: str = "") -> m.Notification:
    facts = facts or {}
    cust = None
    if work_order:
        cust = db.get(m.Customer, work_order.customer_id)
    if recipient_type == "customer" and cust:
        recipient_id = recipient_id or cust.id
        recipient_name = recipient_name or cust.name
        channel = channel or (cust.preferred_channel if cust.preferred_channel != "call" else "sms")
    channel = channel or "app"
    body = _compose(kind, facts)
    status = _deliver(channel, body)
    note = m.Notification(work_order_id=work_order.id if work_order else None,
                          recipient_type=recipient_type, recipient_id=recipient_id,
                          recipient_name=recipient_name, channel=channel, kind=kind,
                          subject=subject, body=body, status=status)
    db.add(note)
    db.commit()
    hub.publish("notifications", "notification.sent", {
        "id": note.id, "recipient_type": recipient_type, "recipient_name": recipient_name,
        "channel": channel, "kind": kind, "body": body,
        "work_order_id": work_order.id if work_order else None,
        "at": note.at.isoformat()})
    return note


# convenience wrappers --------------------------------------------------------
def notify_assignment(db: Session, wo: m.WorkOrder, tech: m.Technician) -> None:
    notify(db, "confirmation", work_order=wo,
           facts={"tech_name": tech.name, "eta": wo.scheduled_start})


def notify_delay(db: Session, wo: m.WorkOrder, reason: str) -> None:
    tech = db.get(m.Technician, wo.assigned_tech_id) if wo.assigned_tech_id else None
    notify(db, "delay", work_order=wo,
           facts={"tech_name": tech.name if tech else "your technician",
                  "eta": wo.scheduled_start, "reason": reason})


def notify_emergency(db: Session, wo: m.WorkOrder) -> None:
    notify(db, "emergency", work_order=wo, channel="sms", facts={})


def list_notifications(db: Session, limit: int = 40) -> list[dict]:
    rows = db.query(m.Notification).order_by(m.Notification.at.desc()).limit(limit).all()
    return [{"id": n.id, "recipient_type": n.recipient_type, "recipient_name": n.recipient_name,
             "channel": n.channel, "kind": n.kind, "body": n.body, "status": n.status,
             "work_order_id": n.work_order_id, "at": n.at.isoformat()} for n in rows]
