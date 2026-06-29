"""Synthetic data generator (10-POC §5, 05-DB §6) — the single most important demo enabler.

Produces realistic geography, technicians (skills/certs/vans/perf), customers/assets,
~hundreds of resolved historical work orders (to train ML + feed analytics), and a live
morning queue of open work. Deterministic (seeded RNG) so the demo is reproducible.

Run:  python -m app.seed --vertical telecom --reset
"""
from __future__ import annotations

import argparse
import random
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete
from sqlalchemy.orm import Session

from . import models as m
from .ai import ml
from .config import settings
from .db import SessionLocal, init_db
from .verticals import VerticalPack, get_pack

# Metro centres (lat, lng). DEMO_CITY selects one; default Bengaluru.
CITY_CENTERS = {
    "Bengaluru": (12.9716, 77.5946),
    "Austin": (30.2672, -97.7431),
    "London": (51.5074, -0.1278),
}
ZONES = ["central", "north", "south", "east", "west"]
ZONE_OFFSETS = {
    "central": (0.0, 0.0),
    "north": (0.06, 0.0),
    "south": (-0.06, 0.0),
    "east": (0.0, 0.07),
    "west": (0.0, -0.07),
}

FIRST = ["John", "Maria", "Sam", "Aisha", "David", "Priya", "Carlos", "Mei", "Omar", "Sara",
         "Liam", "Nina", "Raj", "Elena", "Tom", "Fatima", "Ivan", "Grace", "Hugo", "Lena"]
LAST = ["D.", "L.", "K.", "Khan", "Rao", "Mendez", "Chen", "Park", "Singh", "Costa",
        "Walsh", "Patel", "Ali", "Novak", "Reed", "Haddad", "Ortiz", "Lim", "Diaz", "Cruz"]


def _rng(seed: int = 42) -> random.Random:
    return random.Random(seed)


def _point(center, zone, rng: random.Random, spread=0.025):
    clat, clng = center
    olat, olng = ZONE_OFFSETS[zone]
    return (clat + olat + rng.uniform(-spread, spread),
            clng + olng + rng.uniform(-spread, spread))


def _wipe(db: Session) -> None:
    for model in (m.AIRecCandidate, m.AIRecommendation, m.DispatchDecision, m.DispatchEvent,
                  m.CustomerFeedback, m.ServiceReport, m.WOAttachment, m.WOChecklistResult,
                  m.WOStatusHistory, m.JobVisit, m.Notification, m.WorkOrderPart, m.WorkOrderSkill,
                  m.WorkOrder, m.ServiceRequest, m.PredictionLog, m.AuditLog, m.VanInventory,
                  m.DepotInventory, m.TechCertification, m.TechSkill, m.Technician,
                  m.Warranty, m.Asset, m.ServiceLocation, m.Customer, m.Part, m.Skill):
        db.execute(delete(model))
    db.commit()


def _seed_catalogs(db: Session, pack: VerticalPack) -> tuple[dict, dict]:
    skills: dict[str, m.Skill] = {}
    for code, name in pack.skills.items():
        s = m.Skill(code=code, name=name, vertical=pack.key)
        db.add(s)
        skills[code] = s
    parts: dict[str, m.Part] = {}
    for sku, (name, cost) in pack.parts.items():
        p = m.Part(sku=sku, name=name, cost=cost, vertical=pack.key)
        db.add(p)
        parts[sku] = p
    db.flush()
    return skills, parts


def _seed_depot(db: Session, pack: VerticalPack, parts: dict, center, rng) -> None:
    lat, lng = _point(center, "central", rng, spread=0.005)
    for sku, part in parts.items():
        db.add(m.DepotInventory(depot_id="depot-1", lat=lat, lng=lng, part_id=part.id,
                                qty=rng.randint(20, 80)))


def _seed_technicians(db: Session, pack: VerticalPack, skills: dict, parts: dict,
                      center, n: int, rng) -> list[m.Technician]:
    techs: list[m.Technician] = []
    skill_codes = list(pack.skills.keys())
    now = datetime.now(timezone.utc)

    # --- Demo "signature" technicians for telecom (Scene 3 reproducibility) ---
    signature: list[dict] = []
    if pack.key == "telecom":
        signature = [
            dict(name="John D.", zone="central", skills={"fiber_repair": 5, "ont_install": 4},
                 van=["ONT-200", "FIBER-PATCH", "SPLICE-KIT"], perf=95, ftfr=0.95, load=120, near=0.01),
            dict(name="Maria L.", zone="central", skills={"fiber_repair": 4, "network_config": 4},
                 van=["ONT-200", "ROUTER-AC"], perf=88, ftfr=0.9, load=430, near=0.05),
            dict(name="Sam K.", zone="central", skills={"fiber_repair": 3, "ont_install": 3},
                 van=["FIBER-PATCH", "ROUTER-AC"], perf=82, ftfr=0.84, load=200, near=0.02),
        ]

    def make_tech(name, zone, skill_map, van_skus, perf, ftfr, load, near=None) -> m.Technician:
        hlat, hlng = _point(center, zone, rng)
        if near is not None:
            clat, clng = center
            hlat, hlng = clat + rng.uniform(-near, near), clng + rng.uniform(-near, near)
        t = m.Technician(
            name=name, zone=zone, home_lat=hlat, home_lng=hlng, cur_lat=hlat, cur_lng=hlng,
            employment_type=rng.choice(["employee", "employee", "contractor"]),
            shift_start_hour=8, shift_end_hour=18,
            perf_score=perf, ftfr=ftfr, on_time_pct=round(rng.uniform(0.82, 0.98), 2),
            csat=round(rng.uniform(4.0, 5.0), 1), productivity=round(rng.uniform(4.5, 7.0), 1),
            assigned_minutes_today=load,
            email=f"{name.split()[0].lower()}@fieldmind.example",
            phone=f"+1-555-{rng.randint(1000, 9999)}",
        )
        db.add(t)
        db.flush()
        for code, lvl in skill_map.items():
            db.add(m.TechSkill(technician_id=t.id, skill_id=skills[code].id, level=lvl,
                               years=round(rng.uniform(1, 12), 1)))
        for sku in van_skus:
            if sku in parts:
                db.add(m.VanInventory(technician_id=t.id, part_id=parts[sku].id, qty=rng.randint(1, 3)))
        return t

    for sig in signature:
        techs.append(make_tech(sig["name"], sig["zone"], sig["skills"], sig["van"],
                               sig["perf"], sig["ftfr"], sig["load"], sig["near"]))

    # --- Fill the rest, guaranteeing skill coverage per zone ---
    for i in range(n - len(signature)):
        name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
        zone = ZONES[i % len(ZONES)]
        k = rng.randint(1, 3)
        chosen = rng.sample(skill_codes, k)
        # ensure the primary required skills stay well covered
        if i % 3 == 0:
            chosen = list({skill_codes[i % len(skill_codes)], *chosen})
        skill_map = {c: rng.randint(2, 5) for c in chosen}
        van = rng.sample(list(parts.keys()), rng.randint(1, min(4, len(parts))))
        t = make_tech(name, zone, skill_map,
                      van, perf=rng.randint(70, 96), ftfr=round(rng.uniform(0.72, 0.96), 2),
                      load=rng.randint(0, 360))
        # certifications: some valid, some expiring/expired (constraint demo)
        for code in chosen:
            if rng.random() < 0.25:
                exp = now + timedelta(days=rng.choice([-10, 20, 200, 400]))
                db.add(m.TechCertification(technician_id=t.id, cert_code=f"{code}_cert",
                                           name=f"{code} certification",
                                           issued_at=now - timedelta(days=400),
                                           expires_at=exp))
        # gas-safe cert for utilities (hard constraint on gas leaks)
        if pack.key == "utilities" and "gas_safe" in skill_map and rng.random() < 0.7:
            db.add(m.TechCertification(technician_id=t.id, cert_code="gas_safe_cert",
                                       name="Gas Safe", issued_at=now - timedelta(days=100),
                                       expires_at=now + timedelta(days=300)))
        techs.append(t)
    db.flush()
    return techs


def _seed_demo_customer(db: Session, pack: VerticalPack, center, rng) -> tuple:
    """A fixed, central-zone customer near the signature techs so the demo reproduces
    (Scene 2/3: Priya's fiber outage -> John D. ~3 km away)."""
    clat, clng = center
    name = "Priya Sharma" if pack.key == "telecom" else "Demo Customer"
    # standard residential tier -> the fiber outage classifies as P2 High (per the demo script)
    c = m.Customer(name=name, customer_type="residential", vip_tier="standard",
                   contract_tier="silver", email="priya@example.com",
                   primary_phone="+1-555-0001", churn_risk=0.15)
    db.add(c)
    db.flush()
    loc = m.ServiceLocation(customer_id=c.id, label="Home",
                            address="12 Central Ave, Downtown",
                            lat=clat + rng.uniform(-0.012, 0.012),
                            lng=clng + rng.uniform(-0.012, 0.012), zone="central")
    db.add(loc)
    db.flush()
    asset = m.Asset(customer_id=c.id, location_id=loc.id, asset_type=pack.asset_types[0],
                    make="Nokia", model="ONT-G140", serial="SN-DEMO-1",
                    installed_at=datetime.now(timezone.utc) - timedelta(days=400))
    db.add(asset)
    db.flush()
    return (c, loc, asset)


def _seed_customers(db: Session, pack: VerticalPack, center, n: int, rng) -> list[tuple]:
    out = []
    asset_for_skill = {it.skill_code: pack.asset_types[0] for it in pack.issues}
    for i in range(n):
        ctype = rng.choice(["residential", "residential", "business"])
        vip = rng.choices(["standard", "priority", "vip"], weights=[0.7, 0.22, 0.08])[0]
        tier = rng.choices(["bronze", "silver", "gold", "platinum"], weights=[0.3, 0.4, 0.2, 0.1])[0]
        name = (f"{rng.choice(FIRST)} {rng.choice(LAST)}" if ctype == "residential"
                else f"{rng.choice(['Acme', 'Globex', 'Initech', 'Umbrella', 'Soylent'])} "
                     f"{rng.choice(['Corp', 'Ltd', 'Inc', 'Group'])}")
        c = m.Customer(name=name, customer_type=ctype, vip_tier=vip, contract_tier=tier,
                       email=f"cust{i}@example.com", primary_phone=f"+1-555-{rng.randint(1000,9999)}",
                       churn_risk=round(rng.uniform(0.02, 0.4), 2))
        db.add(c)
        db.flush()
        zone = rng.choice(ZONES)
        lat, lng = _point(center, zone, rng)
        loc = m.ServiceLocation(customer_id=c.id, label="Home" if ctype == "residential" else "Site",
                                address=f"{rng.randint(1, 999)} Demo St, {zone.title()}",
                                lat=lat, lng=lng, zone=zone)
        db.add(loc)
        db.flush()
        atype = rng.choice(pack.asset_types)
        asset = m.Asset(customer_id=c.id, location_id=loc.id, asset_type=atype,
                        make=rng.choice(["Acme", "Nokia", "Cisco", "Carrier", "GE"]),
                        model=f"M{rng.randint(100,999)}", serial=f"SN{rng.randint(10000,99999)}",
                        installed_at=datetime.now(timezone.utc) - timedelta(days=rng.randint(60, 2000)))
        db.add(asset)
        db.flush()
        # warranty coverage on ~45% of assets (FR-1.4 / UC-5)
        if rng.random() < 0.45:
            db.add(m.Warranty(asset_id=asset.id, type=rng.choice(["manufacturer", "extended", "service_plan"]),
                              covers="parts,labor",
                              start_date=datetime.now(timezone.utc) - timedelta(days=rng.randint(30, 700)),
                              end_date=datetime.now(timezone.utc) + timedelta(days=rng.randint(30, 700))))
        out.append((c, loc, asset))
    return out


def _seed_history(db: Session, pack: VerticalPack, customers, techs, n: int, rng) -> list[dict]:
    """Resolved WOs with outcomes -> trains duration model + analytics baseline."""
    training: list[dict] = []
    now = datetime.now(timezone.utc)
    skill_by_code = {s.code: s for s in db.query(m.Skill).all()}
    for i in range(n):
        c, loc, asset = rng.choice(customers)
        issue = rng.choice(pack.issues)
        created = now - timedelta(days=rng.randint(1, 120), minutes=rng.randint(0, 600))
        priority = ml.predict_priority(issue, c.vip_tier, c.contract_tier)
        est = ml.predict_duration(issue, created, vip=(c.vip_tier == "vip"))["est_duration_min"]
        tech = rng.choice(techs)
        # actual duration: noisy around est; FTFR depends on whether tech had the skill
        has_skill = any(ts.skill_id == skill_by_code[issue.skill_code].id and ts.level >= issue.min_level
                        for ts in db.query(m.TechSkill).filter_by(technician_id=tech.id).all())
        actual = max(20, int(est * rng.uniform(0.75, 1.4)))
        ftf = rng.random() < (tech.ftfr if has_skill else tech.ftfr * 0.6)
        wo = m.WorkOrder(
            wo_number=f"WO-{10000 + i}", customer_id=c.id, location_id=loc.id, asset_id=asset.id,
            vertical=pack.key, issue_category=issue.category, issue_subtype=issue.subtype,
            description=issue.keywords[0], priority=priority,
            est_duration_min=est, actual_duration_min=actual, fixed_first_time=ftf,
            classification_confidence=round(rng.uniform(0.7, 0.97), 2),
            status="closed", assigned_tech_id=tech.id,
            sla_due_at=ml.sla_due(pack, priority, created),
            scheduled_start=created, scheduled_end=created + timedelta(minutes=actual),
            created_at=created, updated_at=created + timedelta(minutes=actual),
        )
        db.add(wo)
        db.flush()
        db.add(m.WorkOrderSkill(work_order_id=wo.id, skill_id=skill_by_code[issue.skill_code].id,
                                min_level=issue.min_level))
        # feedback for CSAT analytics
        if rng.random() < 0.7:
            rating = rng.choices([5, 4, 3, 2], weights=[0.5, 0.3, 0.15, 0.05])[0]
            db.add(m.CustomerFeedback(work_order_id=wo.id, customer_id=c.id, rating=rating,
                                      sentiment=round((rating - 3) / 2, 2)))
        training.append({"issue": issue, "hour": created.hour,
                         "vip": c.vip_tier == "vip", "actual_duration_min": actual})
    db.flush()
    return training


def _seed_live_queue(db: Session, pack: VerticalPack, customers, n: int, rng) -> None:
    """A believable morning of open work — triaged (offline) and awaiting dispatch."""
    now = datetime.now(timezone.utc)
    skill_by_code = {s.code: s for s in db.query(m.Skill).all()}
    part_by_sku = {p.sku: p for p in db.query(m.Part).all()}
    base = db.query(m.WorkOrder).count()
    for i in range(n):
        c, loc, asset = rng.choice(customers)
        # weight toward the demo's fiber-outage and high-priority work
        issue = rng.choices(pack.issues, weights=[5, 2, 2, 1, 1][:len(pack.issues)])[0]
        created = now - timedelta(minutes=rng.randint(2, 90))
        priority = ml.predict_priority(issue, c.vip_tier, c.contract_tier)
        est = ml.predict_duration(issue, created, vip=(c.vip_tier == "vip"))["est_duration_min"]
        sr = m.ServiceRequest(customer_id=c.id, location_id=loc.id, asset_id=asset.id,
                              channel=rng.choice(["app", "web", "phone", "chat"]),
                              raw_text=rng.choice(issue.keywords), status="triaged",
                              created_at=created)
        db.add(sr)
        db.flush()
        wo = m.WorkOrder(
            wo_number=f"WO-{20000 + base + i}", request_id=sr.id, customer_id=c.id,
            location_id=loc.id, asset_id=asset.id, vertical=pack.key,
            issue_category=issue.category, issue_subtype=issue.subtype,
            description=sr.raw_text, priority=priority, est_duration_min=est,
            classification_confidence=round(rng.uniform(0.78, 0.96), 2),
            status="triaged", sla_due_at=ml.sla_due(pack, priority, created), created_at=created,
        )
        db.add(wo)
        db.flush()
        db.add(m.WorkOrderSkill(work_order_id=wo.id, skill_id=skill_by_code[issue.skill_code].id,
                                min_level=issue.min_level))
        for sku in issue.parts:
            if sku in part_by_sku:
                db.add(m.WorkOrderPart(work_order_id=wo.id, part_id=part_by_sku[sku].id, qty=1))
    db.flush()


def seed_all(db: Session, vertical: str | None = None, n_techs: int = 80,
             n_customers: int = 220, n_history: int = 700, n_queue: int = 14,
             reset: bool = True, train: bool = True) -> dict:
    vertical = vertical or settings.demo_vertical
    pack = get_pack(vertical)
    center = CITY_CENTERS.get(settings.demo_city, CITY_CENTERS["Bengaluru"])
    rng = _rng()

    if reset:
        _wipe(db)

    skills, parts = _seed_catalogs(db, pack)
    _seed_depot(db, pack, parts, center, rng)
    techs = _seed_technicians(db, pack, skills, parts, center, n_techs, rng)
    demo_customer = _seed_demo_customer(db, pack, center, rng)
    customers = [demo_customer] + _seed_customers(db, pack, center, n_customers, rng)
    training = _seed_history(db, pack, customers, techs, n_history, rng)
    _seed_live_queue(db, pack, customers, n_queue, rng)
    db.commit()

    trained = {"trained": False}
    if train:
        trained = ml.train_models(training)

    from .ai import rag
    rag_index = rag.build_index(db)

    return {
        "rag": rag_index,
        "vertical": vertical,
        "city": settings.demo_city,
        "technicians": len(techs),
        "customers": len(customers),
        "history_work_orders": n_history,
        "live_queue": n_queue,
        "training": trained,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed FieldMind AI demo data")
    parser.add_argument("--vertical", default=settings.demo_vertical,
                        choices=["telecom", "hvac", "utilities"])
    parser.add_argument("--techs", type=int, default=80)
    parser.add_argument("--customers", type=int, default=220)
    parser.add_argument("--history", type=int, default=700)
    parser.add_argument("--queue", type=int, default=14)
    parser.add_argument("--reset", action="store_true", default=True)
    args = parser.parse_args()

    init_db()
    db = SessionLocal()
    try:
        summary = seed_all(db, args.vertical, args.techs, args.customers, args.history,
                           args.queue, reset=args.reset)
    finally:
        db.close()
    print("Seed complete:")
    for k, v in summary.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
