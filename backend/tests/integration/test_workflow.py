"""API integration tests (docs/testing §4.2). Run only when Postgres is up.

Exercises intake -> understand -> dispatch -> confirm against a real database via
FastAPI's TestClient, plus idempotency and the slot-lock 409.
"""
from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

from app import models
from app.db import SessionLocal
from app.main import app

client = TestClient(app, headers={"Authorization": "Bearer demo"})


def _make_world():
    """Minimal world: one banking site in DE-MUC-01 + a fiber-certified tech."""
    with SessionLocal() as db:
        for code, name, cat in [("FTTH_CERTIFIED", "FTTH", "fiber"), ("OTDR", "OTDR", "fiber")]:
            db.add(models.Skill(code=code, name=name, category=cat))
        part = models.PartsCatalog(code="FPC-SC-2M", name="Patch", category="fiber")
        db.add(part)
        for tier, pri, resp, restore in [("banking", "P1", 240, 1440), ("banking", "P3", 1440, 4320)]:
            db.add(models.SLAPolicy(customer_tier=tier, priority=pri, response_mins=resp, restore_mins=restore))
        cust = models.Customer(name="ACME Bank", tier="banking")
        db.add(cust)
        db.flush()
        site = models.Site(customer_id=cust.id, address="1 Main St", zone="DE-MUC-01",
                           lat=48.137, lng=11.575, equipment=[], downstream_customers=300, is_backhaul=True)
        db.add(site)
        tech = models.Technician(name="Raj K.", zone="DE-MUC-01", home_lat=48.139, home_lng=11.576,
                                 shift_start="06:00", shift_end="22:00", active=True,
                                 ftf_rate=0.95, tech_ftf={"fiber": 0.95})
        db.add(tech)
        db.flush()
        skills = {s.code: s for s in db.query(models.Skill).all()}
        for code in ("FTTH_CERTIFIED", "OTDR"):
            db.add(models.TechnicianSkill(technician_id=tech.id, skill_id=skills[code].id, certified=True, proficiency=5))
        db.add(models.VanInventory(technician_id=tech.id, part_id=part.id, qty=3))
        db.commit()
        return str(site.id), str(tech.id)


def _make_world_two_techs():
    """One banking site + two fiber-certified techs in the same zone (for reassign)."""
    with SessionLocal() as db:
        for code, name, cat in [("FTTH_CERTIFIED", "FTTH", "fiber"), ("OTDR", "OTDR", "fiber")]:
            db.add(models.Skill(code=code, name=name, category=cat))
        part = models.PartsCatalog(code="FPC-SC-2M", name="Patch", category="fiber")
        db.add(part)
        for tier, pri, resp, restore in [("banking", "P1", 240, 1440), ("banking", "P3", 1440, 4320)]:
            db.add(models.SLAPolicy(customer_tier=tier, priority=pri, response_mins=resp, restore_mins=restore))
        cust = models.Customer(name="ACME Bank", tier="banking")
        db.add(cust)
        db.flush()
        site = models.Site(customer_id=cust.id, address="1 Main St", zone="DE-MUC-01",
                           lat=48.137, lng=11.575, equipment=[], downstream_customers=300, is_backhaul=True)
        db.add(site)
        db.flush()
        tech_ids = []
        # Different home positions so the deterministic ranking has a clear order.
        for nm, dlat in [("Raj K.", 0.002), ("Mara L.", 0.02)]:
            t = models.Technician(name=nm, zone="DE-MUC-01", home_lat=48.137 + dlat, home_lng=11.575,
                                  shift_start="06:00", shift_end="22:00", active=True,
                                  ftf_rate=0.95, tech_ftf={"fiber": 0.95})
            db.add(t)
            db.flush()
            skills = {s.code: s for s in db.query(models.Skill).all()}
            for code in ("FTTH_CERTIFIED", "OTDR"):
                db.add(models.TechnicianSkill(technician_id=t.id, skill_id=skills[code].id, certified=True, proficiency=5))
            db.add(models.VanInventory(technician_id=t.id, part_id=part.id, qty=3))
            tech_ids.append(str(t.id))
        db.commit()
        return str(site.id), tech_ids


def _intake_understand_dispatch(site_id):
    wo_id = client.post("/api/v1/work-orders", json={
        "site_id": site_id, "source_channel": "web",
        "raw_text": "Internet aus, rotes LOS-Licht am Glasfaser-Kästchen.",
    }).json()["work_order_id"]
    client.post(f"/api/v1/work-orders/{wo_id}/understand")
    recs = client.post(f"/api/v1/work-orders/{wo_id}/dispatch", json={}).json()["recommendations"]
    return wo_id, recs


def test_decline_auto_reassigns_to_next_technician():
    site_id, _ = _make_world_two_techs()
    wo_id, recs = _intake_understand_dispatch(site_id)
    assert len(recs) >= 2, "need two eligible techs to exercise reassignment"
    first, second = recs[0]["technician_id"], recs[1]["technician_id"]

    aid = client.post("/api/v1/assignments", json={
        "work_order_id": wo_id, "technician_id": first,
    }).json()["assignment_id"]

    r = client.patch(f"/api/v1/assignments/{aid}/status",
                     json={"to_state": "declined", "reason": "safety concern"})
    assert r.status_code == 200
    body = r.json()
    # the disruption event is still recorded (Agent 3 / analytics path untouched)
    assert body.get("disruption_event_id")
    # ...and the job auto-walks down to the next-ranked technician
    assert body.get("reassigned_to", {}).get("id") == second
    new_aid = body["new_assignment_id"]
    assert new_aid != aid

    with SessionLocal() as db:
        new_a = db.get(models.Assignment, uuid.UUID(new_aid))
        assert new_a is not None
        assert str(new_a.technician_id) == second
        assert new_a.state == "notified"
        wo = db.get(models.WorkOrder, uuid.UUID(wo_id))
        assert wo.status == "dispatched"


def test_decline_with_no_eligible_tech_returns_to_queue():
    site_id, tech_id = _make_world()  # single technician
    wo_id, recs = _intake_understand_dispatch(site_id)
    assert recs, "expected one eligible technician"

    aid = client.post("/api/v1/assignments", json={
        "work_order_id": wo_id, "technician_id": tech_id,
    }).json()["assignment_id"]

    r = client.patch(f"/api/v1/assignments/{aid}/status",
                     json={"to_state": "declined", "reason": "safety concern"})
    assert r.status_code == 200
    body = r.json()
    assert body.get("disruption_event_id")
    assert "reassigned_to" not in body  # the only eligible tech just declined
    with SessionLocal() as db:
        wo = db.get(models.WorkOrder, uuid.UUID(wo_id))
        assert wo.status == "understood"  # back in the queue for manual action


def test_happy_path_intake_to_dispatch():
    site_id, tech_id = _make_world()
    r = client.post("/api/v1/work-orders", json={
        "site_id": site_id, "source_channel": "web",
        "raw_text": "Internet aus, rotes LOS-Licht am Glasfaser-Kästchen.",
    })
    assert r.status_code == 201
    wo_id = r.json()["work_order_id"]

    r = client.post(f"/api/v1/work-orders/{wo_id}/understand")
    assert r.status_code == 200
    assert r.json()["routing_decision"] in ("auto_proceed", "dispatcher_review")

    r = client.post(f"/api/v1/work-orders/{wo_id}/dispatch", json={})
    body = r.json()
    assert body["recommendations"], "expected at least one eligible technician"
    assert body["recommendations"][0]["dispatch_score"] > 0
    assert body["recommendations"][0]["reason"]

    r = client.post("/api/v1/assignments", json={"work_order_id": wo_id, "technician_id": tech_id})
    assert r.status_code == 201
    assert r.json()["state"] in ("proposed", "notified")


def test_idempotent_intake():
    site_id, _ = _make_world()
    headers = {"Idempotency-Key": "abc-123", "Authorization": "Bearer demo"}
    body = {"site_id": site_id, "source_channel": "web", "raw_text": "x"}
    r1 = client.post("/api/v1/work-orders", json=body, headers=headers)
    r2 = client.post("/api/v1/work-orders", json=body, headers=headers)
    assert r1.json()["work_order_id"] == r2.json()["work_order_id"]


def test_illegal_status_transition_returns_409():
    site_id, tech_id = _make_world()
    wo_id = client.post("/api/v1/work-orders", json={
        "site_id": site_id, "source_channel": "web", "raw_text": "Fibre down, red LOS light."
    }).json()["work_order_id"]
    client.post(f"/api/v1/work-orders/{wo_id}/understand")
    client.post(f"/api/v1/work-orders/{wo_id}/dispatch", json={})
    aid = client.post("/api/v1/assignments", json={"work_order_id": wo_id, "technician_id": tech_id}).json()["assignment_id"]
    # proposed/notified -> completed is illegal
    r = client.patch(f"/api/v1/assignments/{aid}/status", json={"to_state": "completed"})
    assert r.status_code == 409
