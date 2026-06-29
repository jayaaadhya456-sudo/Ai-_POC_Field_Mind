"""Synthetic-world generator (docs/01 §5, docs/03 §7).

Everything is generated locally — no PII, no scraping. A fixed seed
(OPTIMIZER_SEED) makes every demo run reproducible. Volumes are kept modest so
the DB is trivial and the only thing you ever meter is live LLM calls.

    python -m scripts.seed

Produces: telecom skill taxonomy, parts catalogue, SLA + criticality matrices,
~30 customers, ~40 sites, ~50 technicians (skills/certs/proficiency/tech-FTF/van
inventory), ~200 work orders (mixed channel/language/quality, ~70% pre-understood
in stub mode), a co-located mass-outage alarm cluster, and pre-seeded
assignments + outcomes so the "before" KPIs have data on day one.
"""
from __future__ import annotations

import random
from datetime import datetime, time, timedelta, timezone

from faker import Faker
from sqlalchemy import delete

from app import models
from app.agents.understanding import run_understanding
from app.auth import ensure_demo_users
from app.config import settings
from app.db import Base, SessionLocal, engine
from app.domains import get_domain
from app.repo import build_understanding_ctx, sla_lookup_factory
from app.services.llm import build_extract_fn

SEED = settings.optimizer_seed
random.seed(SEED)
fake = Faker(["de_DE", "fr_FR", "en_GB"])
Faker.seed(SEED)

# All industry vocabulary (skills, parts, zones, SLA, criticality, alarm texts,
# branding) comes from the active domain pack — switch with the DOMAIN env var.
DOMAIN = get_domain()

def _jitter(base: float, spread: float = 0.05) -> float:
    return round(base + random.uniform(-spread, spread), 5)


def wipe(db) -> None:
    for tbl in reversed(Base.metadata.sorted_tables):
        db.execute(delete(tbl))
    db.commit()


def seed_reference(db) -> dict:
    skills = {}
    for code, name, cat in DOMAIN.skills:
        s = models.Skill(code=code, name=name, category=cat)
        db.add(s)
        skills[code] = s
    parts = {}
    for code, name, cat in DOMAIN.parts:
        p = models.PartsCatalog(code=code, name=name, category=cat)
        db.add(p)
        parts[code] = p
    for tier, w in DOMAIN.criticality.items():
        db.add(models.CriticalityWeight(customer_tier=tier, weight=w))
    for tier in DOMAIN.tiers:
        for pri, (resp, restore) in DOMAIN.sla_matrix.items():
            scale = 0.5 + (1.0 - DOMAIN.criticality[tier]) * 0.8  # stricter SLA for critical tiers
            db.add(models.SLAPolicy(
                customer_tier=tier, priority=pri,
                response_mins=int(resp * scale), restore_mins=int(restore * scale),
            ))
    db.commit()
    return {"skills": skills, "parts": parts}


def seed_customers_sites(db) -> list[models.Site]:
    sites = []
    for _ in range(30):
        tier = random.choices(DOMAIN.tiers, weights=DOMAIN.tier_weights)[0]
        cust = models.Customer(name=random.choice(DOMAIN.customer_names), tier=tier)
        db.add(cust)
        db.flush()
        n_sites = random.randint(1, 2)
        for _ in range(n_sites):
            zone, zlat, zlng = random.choice(DOMAIN.zones)
            critical_node = random.random() < DOMAIN.critical_node_prob
            magnitude = DOMAIN.magnitude_fn(tier, critical_node)
            equip = random.choice(DOMAIN.asset_types)
            site = models.Site(
                customer_id=cust.id, address=DOMAIN.address_fn(), zone=zone,
                lat=_jitter(zlat), lng=_jitter(zlng), equipment=equip,
                downstream_customers=magnitude, is_backhaul=critical_node,
            )
            db.add(site)
            sites.append(site)
    db.commit()
    return sites


def seed_technicians(db, ref: dict) -> list[models.Technician]:
    techs = []
    skills = ref["skills"]
    parts = ref["parts"]
    wide_shift = (time(6, 0), time(22, 0))
    cat_names = [c for c, _ in DOMAIN.tech_categories]
    n_zones = len(DOMAIN.zones)
    for i in range(50):
        zone, zlat, zlng = DOMAIN.zones[i % n_zones]
        # Guarantee every zone is staffed with at least one technician of every
        # category, so any fault type is dispatchable in any zone (no "0 eligible"
        # on a hero ticket). With ~10 techs/zone and ≤6 categories, the first pass
        # of slots covers all categories; the rest add depth to the heavier ones.
        slot = i // n_zones
        primary = cat_names[slot % len(cat_names)]
        # The first coverage pass per zone (one tech per category) is always active,
        # so every zone keeps a live specialist of every category even after the
        # ~6% inactive roll applied to the extra depth techs.
        is_active = True if slot < len(cat_names) else (random.random() > 0.06)
        tech = models.Technician(
            name=fake.name(), zone=zone,
            home_lat=_jitter(zlat), home_lng=_jitter(zlng),
            shift_start=wide_shift[0], shift_end=wide_shift[1],
            active=is_active,  # guaranteed-coverage techs active; extras add realism
            ftf_rate=round(random.uniform(0.74, 0.92), 3),
            tech_ftf={primary: round(random.uniform(0.85, 0.97), 3)},
            avg_rating=round(random.uniform(3.6, 4.9), 2),
            sla_hit_rate=round(random.uniform(0.78, 0.96), 3),
        )
        db.add(tech)
        db.flush()
        # skills: all of primary category + a couple cross-skills
        codes = set(DOMAIN.category_skills[primary])
        for _ in range(random.randint(0, 2)):
            codes.add(random.choice([c for c, _, _ in DOMAIN.skills]))
        for code in codes:
            db.add(models.TechnicianSkill(
                technician_id=tech.id, skill_id=skills[code].id,
                certified=True, proficiency=random.randint(3, 5),
            ))
        # van inventory: primary-category parts + a generic part every tech carries
        van = set(DOMAIN.category_parts.get(primary, [])) | {DOMAIN.generic_van_part}
        for code in van:
            db.add(models.VanInventory(technician_id=tech.id, part_id=parts[code].id, qty=random.randint(1, 4)))
        techs.append(tech)
    db.commit()
    return techs


def seed_work_orders(db, sites: list[models.Site]) -> list[models.WorkOrder]:
    wos = []
    now = datetime.now(timezone.utc)
    cat_names = [c for c, _ in DOMAIN.wo_categories]
    cat_weights = [w for _, w in DOMAIN.wo_categories]
    chan_names = [c for c, _ in DOMAIN.channels]
    chan_weights = [w for _, w in DOMAIN.channels]

    # Flagship hero ticket (e.g. German LOS for telecom, inverter high-temp for renewable).
    fz = DOMAIN.flagship["zone"]
    flagship_pool = [s for s in sites if s.zone == fz]
    flagship_site = flagship_pool[0] if flagship_pool else sites[0]
    # Make the hero ticket land on a named, top-criticality account (e.g. Al Razi
    # Hospital / Vena Solar APAC-01) so the demo's customer, impact + SLA read right.
    flag_cust = db.get(models.Customer, flagship_site.customer_id)
    if flag_cust:
        flag_cust.tier = DOMAIN.tiers[0]
        if DOMAIN.flagship.get("customer"):
            flag_cust.name = DOMAIN.flagship["customer"]
    # Scale the hero site to its (now top) criticality so the impact reads big and
    # it registers as a critical / life-safety node.
    flagship_site.is_backhaul = True
    flagship_site.downstream_customers = DOMAIN.magnitude_fn(DOMAIN.tiers[0], True)
    flagship = models.WorkOrder(
        site_id=flagship_site.id, source_channel=chan_names[0],
        raw_text=DOMAIN.flagship["raw_text"],
        status="received", created_at=now - timedelta(minutes=20),
    )
    db.add(flagship)
    wos.append(flagship)

    for _ in range(199):
        site = random.choice(sites)
        cat = random.choices(cat_names, weights=cat_weights)[0]
        raw = random.choice(DOMAIN.raw_templates[cat])
        channel = random.choices(chan_names, weights=chan_weights)[0]
        age = timedelta(minutes=random.randint(5, 60 * 18))
        wo = models.WorkOrder(
            site_id=site.id, source_channel=channel, raw_text=raw,
            status="received", created_at=now - age,
        )
        db.add(wo)
        wos.append(wo)
    db.commit()
    return wos


def understand_subset(db, wos: list[models.WorkOrder], fraction: float = 0.72) -> None:
    """Pre-run Agent 1 (stub) on a subset so the queue is populated with chips."""
    extract_fn = build_extract_fn("stub", settings.llm_model_reasoning)
    sla_lookup = sla_lookup_factory(db)
    n = int(len(wos) * fraction)
    for wo in wos[:n]:
        ctx = build_understanding_ctx(db, wo)
        result = run_understanding(str(wo.id), wo.source_channel, wo.raw_text, ctx, extract_fn, sla_lookup)
        wo.understanding = result["understanding"]
        wo.overall_confidence = result["overall_confidence"]
        wo.routing_decision = result["routing_decision"]
        wo.language = result["language_detected"]
        wo.status = "triage" if result["routing_decision"] == "human_triage" else "understood"
        wo.understood_at = datetime.now(timezone.utc)
    db.commit()


def seed_alarms(db, sites: list[models.Site]) -> list[models.WorkOrder]:
    now = datetime.now(timezone.utc)
    cluster = DOMAIN.outage_cluster
    czone = cluster["zone"]
    # Mass-outage cluster: 6 co-located alarms in the hero zone within ~90s.
    pool = [s for s in sites if s.zone == czone]
    target = pool[0] if pool else sites[0]
    for i in range(6):
        db.add(models.NetworkAlarm(
            alarm_type=cluster["primary_alarm"] if i == 0 else cluster["secondary_alarm"], zone=czone,
            site_id=target.id, raised_at=now - timedelta(seconds=90 - i * 12),
        ))
    # Co-timed complaints/alarms so the cluster surfaces as a linked incident
    # (the correlation worker writes parent_incident_id onto work orders).
    texts = cluster["raw_texts"]
    chan_names = [c for c, _ in DOMAIN.channels]
    cluster_wos: list[models.WorkOrder] = []
    for j in range(3):
        wo = models.WorkOrder(
            site_id=target.id,
            source_channel=chan_names[j % len(chan_names)],
            raw_text=texts[j % len(texts)],
            status="received",
            created_at=now - timedelta(seconds=80 - j * 15),
        )
        db.add(wo)
        cluster_wos.append(wo)
    # A couple of ordinary, unrelated alarms (noise).
    for z, _, _ in random.sample(DOMAIN.zones, 2):
        db.add(models.NetworkAlarm(alarm_type="POWER_FAIL", zone=z, raised_at=now - timedelta(minutes=random.randint(20, 90))))
    db.commit()
    return cluster_wos


def seed_history(db, wos: list[models.WorkOrder], techs: list[models.Technician]) -> None:
    """Pre-seed completed assignments + outcomes so 'before' KPIs have data."""
    now = datetime.now(timezone.utc)
    understood = [w for w in wos if w.status == "understood"]
    sample = understood[: min(150, len(understood))]
    for wo in sample:
        tech = random.choice(techs)
        start = now - timedelta(hours=random.randint(1, 48))
        est = ((wo.understanding or {}).get("est_duration_min") or {}).get("value", 90)
        a = models.Assignment(
            work_order_id=wo.id, technician_id=tech.id, state="completed",
            scheduled_start=start, scheduled_end=start + timedelta(minutes=est),
            eta_mins=random.randint(8, 45), dispatch_score=round(random.uniform(0.6, 0.92), 4),
            confidence=round(random.uniform(0.7, 0.95), 3), reason="seed history",
        )
        db.add(a)
        db.flush()
        ftf = random.random() < 0.90
        db.add(models.Outcome(
            assignment_id=a.id, first_time_fix=ftf,
            actual_duration_mins=est + random.randint(-15, 30),
            estimated_duration_mins=est, sla_met=random.random() < 0.95,
            customer_rating=round(random.uniform(3.5, 5.0), 2),
        ))
    # A handful of live, in-flight assignments for the schedule board.
    fresh = [w for w in understood if w not in sample][:12]
    for k, wo in enumerate(fresh):
        site = db.get(models.Site, wo.site_id)
        zone_techs = [t for t in techs if t.zone == site.zone and t.active]
        if not zone_techs:
            continue
        tech = zone_techs[k % len(zone_techs)]
        start = now.replace(second=0, microsecond=0) + timedelta(minutes=30 + k * 20)
        est = ((wo.understanding or {}).get("est_duration_min") or {}).get("value", 90)
        db.add(models.Assignment(
            work_order_id=wo.id, technician_id=tech.id, state=random.choice(["notified", "accepted"]),
            scheduled_start=start, scheduled_end=start + timedelta(minutes=est),
            eta_mins=random.randint(10, 40), dispatch_score=round(random.uniform(0.7, 0.9), 4),
            confidence=round(random.uniform(0.75, 0.93), 3), reason="seed live board",
        ))
        wo.status = "dispatched"
    db.commit()


def main() -> None:
    # Refresh the active domain + reset the RNG so each run (incl. the in-app
    # demo switcher calling this repeatedly) is deterministic for the chosen pack.
    global DOMAIN
    DOMAIN = get_domain()
    random.seed(SEED)
    Faker.seed(SEED)
    print(f"Seeding domain: {DOMAIN.key}")
    engine()  # build engine
    Base.metadata.create_all(engine())
    with SessionLocal() as db:
        print("Wiping existing data...")
        wipe(db)
        print("Seeding reference data (skills, parts, SLA, criticality)...")
        ref = seed_reference(db)
        print("Seeding customers + sites...")
        sites = seed_customers_sites(db)
        print("Seeding technicians...")
        techs = seed_technicians(db, ref)
        print("Seeding work orders...")
        wos = seed_work_orders(db, sites)
        print("Pre-understanding a subset (stub Agent 1)...")
        understand_subset(db, wos)
        print("Seeding alarms (mass-outage cluster + noise)...")
        seed_alarms(db, sites)
        print("Seeding assignment + outcome history...")
        seed_history(db, wos, techs)
        print("Seeding demo users (bcrypt-hashed)...")
        ensure_demo_users(db)
        # Link the technician demo login to a real technician with active jobs.
        tech_user = db.query(models.User).filter(models.User.email == "tech@fieldmind.local").first()
        busy_tech = (
            db.query(models.Assignment.technician_id)
            .filter(models.Assignment.state.in_(("notified", "accepted")))
            .first()
        )
        if tech_user and busy_tech:
            tech_user.technician_id = busy_tech[0]
            db.commit()

        # try optional RAG embedding of history (no-op if ML extras absent)
        try:
            from app.services.rag import get_retriever
            retriever = get_retriever()
            retriever.add_tickets([
                {"id": str(w.id), "text": w.raw_text, "issue_type": (w.understanding or {}).get("issue_type", {}).get("value")}
                for w in wos if w.understanding
            ])
            print("Embedded history into RAG store.")
        except Exception as e:
            print(f"RAG embedding skipped ({type(e).__name__}); keyword fallback in use.")

        n_alarms = db.query(models.NetworkAlarm).count()
        print(
            f"\nSeeded: {len(techs)} technicians, {len(sites)} sites, "
            f"{len(wos)} work orders, {n_alarms} alarms (6 correlated).\n"
            f"Flagship demo WO id: {wos[0].id}"
        )


if __name__ == "__main__":
    main()
