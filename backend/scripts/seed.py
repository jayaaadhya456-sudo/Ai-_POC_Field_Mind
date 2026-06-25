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
from app.repo import build_understanding_ctx, sla_lookup_factory
from app.services.llm import build_extract_fn

SEED = settings.optimizer_seed
random.seed(SEED)
fake = Faker(["de_DE", "fr_FR", "en_GB"])
Faker.seed(SEED)

# --- Reference data ---------------------------------------------------------
SKILLS = [
    ("FTTH_CERTIFIED", "FTTH Certified", "fiber"),
    ("GPON", "GPON", "fiber"),
    ("OTDR", "OTDR Testing", "fiber"),
    ("FIBER_SPLICING", "Fibre Splicing", "fiber"),
    ("MPLS", "MPLS", "enterprise"),
    ("SDWAN", "SD-WAN", "enterprise"),
    ("BGP", "BGP Routing", "enterprise"),
    ("ENTERPRISE_ROUTING", "Enterprise Routing", "enterprise"),
    ("SWITCHING", "Switching", "enterprise"),
    ("MICROWAVE", "Microwave", "tower"),
    ("TOWER_RF", "Tower RF", "tower"),
    ("LTE_4G", "4G LTE", "tower"),
    ("NR_5G", "5G NR", "tower"),
    ("DWDM", "DWDM", "core"),
    ("CORE_TRANSPORT", "Core Transport", "core"),
    ("NOC_OPS", "NOC Operations", "core"),
    ("POWER_SYSTEMS", "Power Systems", "power"),
    ("BATTERY_DC", "Battery / DC", "power"),
    ("INSTALL_RESIDENTIAL", "Residential Install", "general"),
    ("CPE_CONFIG", "CPE Configuration", "general"),
]

PARTS = [
    ("FPC-SC-2M", "Fibre Patch Cord SC 2m", "fiber"),
    ("ONT-XG-440", "ONT XG-440", "fiber"),
    ("SPLICE-TRAY-12", "Splice Tray 12", "fiber"),
    ("SFP-10G-LR", "SFP+ 10G LR", "enterprise"),
    ("SFP-1G-SX", "SFP 1G SX", "enterprise"),
    ("RTR-ENT-X", "Enterprise Router X", "enterprise"),
    ("RF-JUMPER-1M", "RF Jumper 1m", "tower"),
    ("RRU-MOD-5G", "5G RRU Module", "tower"),
    ("ANT-PANEL-65", "Antenna Panel 65deg", "tower"),
    ("CPE-RTR-AX", "CPE Router AX", "general"),
    ("WIFI-EXT-AX", "Wi-Fi Extender AX", "general"),
    ("BATT-48V-100", "48V 100Ah Battery", "power"),
    ("PSU-DC-2KW", "DC PSU 2kW", "power"),
    ("DWDM-CARD-100", "DWDM 100G Card", "core"),
    ("PATCH-LC-1M", "LC Patch 1m", "fiber"),
]

TIERS = ["healthcare", "emergency", "banking", "government", "enterprise", "premium", "standard"]
CRITICALITY = {
    "healthcare": 1.00, "emergency": 1.00, "banking": 0.85, "government": 0.75,
    "enterprise": 0.65, "premium": 0.55, "standard": 0.40,
}
SLA_MATRIX = {  # (response_mins, restore_mins) per priority, scaled by tier weight
    "P1": (240, 1440), "P2": (480, 2160), "P3": (1440, 4320), "P4": (2880, 8640),
}

ZONES = [
    ("DE-MUC-01", 48.137, 11.575),
    ("DE-MUC-02", 48.150, 11.580),
    ("DE-BER-03", 52.520, 13.405),
    ("FR-PAR-04", 48.857, 2.352),
    ("FR-LYO-05", 45.764, 4.835),
]

CATEGORY_SKILLS = {
    "fiber": ["FTTH_CERTIFIED", "OTDR", "GPON", "FIBER_SPLICING"],
    "enterprise": ["MPLS", "SDWAN", "BGP", "ENTERPRISE_ROUTING", "SWITCHING"],
    "tower": ["TOWER_RF", "NR_5G", "LTE_4G", "MICROWAVE"],
    "core": ["DWDM", "CORE_TRANSPORT", "NOC_OPS"],
    "power": ["POWER_SYSTEMS", "BATTERY_DC"],
    "general": ["INSTALL_RESIDENTIAL", "CPE_CONFIG"],
}
CATEGORY_PARTS = {
    "fiber": ["FPC-SC-2M", "ONT-XG-440", "PATCH-LC-1M"],
    "enterprise": ["SFP-10G-LR", "SFP-1G-SX"],
    "tower": ["RF-JUMPER-1M", "RRU-MOD-5G"],
    "core": ["DWDM-CARD-100"],
    "power": ["BATT-48V-100", "PSU-DC-2KW"],
    "general": ["CPE-RTR-AX", "WIFI-EXT-AX"],
}

RAW_TEMPLATES = {
    "fiber": [
        "Internet aus, rotes LOS-Licht am Glasfaser-Kästchen.",
        "Kein Internet seit heute Morgen, rotes Licht am ONT. Dringend!",
        "Pas d'internet, voyant rouge (LOS) sur la box fibre.",
        "Fibre down, red LOS light on the ONT, total outage.",
    ],
    "enterprise": [
        "MPLS circuit down at HQ, all branch connectivity lost.",
        "Enterprise leased line outage, BGP session dropped.",
        "SD-WAN site offline, failover not working.",
    ],
    "tower": [
        "Tower site degraded, 5G cell not broadcasting, RF alarm.",
        "4G coverage dropped near the mast, antenna issue suspected.",
    ],
    "general": [
        "Internet slow and dropping intermittently in the evenings.",
        "Langsames Internet, WLAN bricht ab.",
        "Connexion lente et instable, ça coupe souvent.",
    ],
}

CHANNELS = ["web", "ivr", "email", "chatbot", "noc"]


def _jitter(base: float, spread: float = 0.05) -> float:
    return round(base + random.uniform(-spread, spread), 5)


def wipe(db) -> None:
    for tbl in reversed(Base.metadata.sorted_tables):
        db.execute(delete(tbl))
    db.commit()


def seed_reference(db) -> dict:
    skills = {}
    for code, name, cat in SKILLS:
        s = models.Skill(code=code, name=name, category=cat)
        db.add(s)
        skills[code] = s
    parts = {}
    for code, name, cat in PARTS:
        p = models.PartsCatalog(code=code, name=name, category=cat)
        db.add(p)
        parts[code] = p
    for tier, w in CRITICALITY.items():
        db.add(models.CriticalityWeight(customer_tier=tier, weight=w))
    for tier in TIERS:
        for pri, (resp, restore) in SLA_MATRIX.items():
            scale = 0.5 + (1.0 - CRITICALITY[tier]) * 0.8  # stricter SLA for critical tiers
            db.add(models.SLAPolicy(
                customer_tier=tier, priority=pri,
                response_mins=int(resp * scale), restore_mins=int(restore * scale),
            ))
    db.commit()
    return {"skills": skills, "parts": parts}


def seed_customers_sites(db) -> list[models.Site]:
    sites = []
    for _ in range(30):
        tier = random.choices(TIERS, weights=[5, 4, 8, 6, 12, 15, 50])[0]
        cust = models.Customer(name=fake.company(), tier=tier)
        db.add(cust)
        db.flush()
        n_sites = random.randint(1, 2)
        for _ in range(n_sites):
            zone, zlat, zlng = random.choice(ZONES)
            backhaul = random.random() < 0.18
            downstream = random.randint(1, 5) if tier in ("standard", "premium") else random.randint(40, 600)
            if backhaul:
                downstream = max(downstream, random.randint(200, 900))
            equip = random.choice([
                [{"type": "ONT", "model": "XG-440"}],
                [{"type": "OLT", "model": "GPON-16"}],
                [{"type": "MPLS_PE", "model": "ASR-9k"}],
                [{"type": "TOWER", "model": "5G-RRU"}],
            ])
            site = models.Site(
                customer_id=cust.id, address=fake.street_address(), zone=zone,
                lat=_jitter(zlat), lng=_jitter(zlng), equipment=equip,
                downstream_customers=downstream, is_backhaul=backhaul,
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
    for i in range(50):
        zone, zlat, zlng = ZONES[i % len(ZONES)]
        # Bias each tech to a primary category; ~40% fiber so the LOS demo bites.
        primary = random.choices(
            ["fiber", "enterprise", "tower", "general", "core", "power"],
            weights=[40, 18, 14, 18, 5, 5],
        )[0]
        tech = models.Technician(
            name=fake.name(), zone=zone,
            home_lat=_jitter(zlat), home_lng=_jitter(zlng),
            shift_start=wide_shift[0], shift_end=wide_shift[1],
            active=random.random() > 0.06,  # a few inactive for realism
            ftf_rate=round(random.uniform(0.74, 0.92), 3),
            tech_ftf={primary: round(random.uniform(0.85, 0.97), 3)},
            avg_rating=round(random.uniform(3.6, 4.9), 2),
            sla_hit_rate=round(random.uniform(0.78, 0.96), 3),
        )
        db.add(tech)
        db.flush()
        # skills: all of primary category + a couple cross-skills
        codes = set(CATEGORY_SKILLS[primary])
        for _ in range(random.randint(0, 2)):
            codes.add(random.choice([c for c, _, _ in SKILLS]))
        for code in codes:
            db.add(models.TechnicianSkill(
                technician_id=tech.id, skill_id=skills[code].id,
                certified=True, proficiency=random.randint(3, 5),
            ))
        # van inventory: primary-category parts + a generic
        van = set(CATEGORY_PARTS.get(primary, [])) | {"CPE-RTR-AX"}
        for code in van:
            db.add(models.VanInventory(technician_id=tech.id, part_id=parts[code].id, qty=random.randint(1, 4)))
        techs.append(tech)
    db.commit()
    return techs


def seed_work_orders(db, sites: list[models.Site]) -> list[models.WorkOrder]:
    wos = []
    now = datetime.now(timezone.utc)
    # Flagship German LOS ticket in DE-MUC-01 (residential) for the demo.
    muc_res = [s for s in sites if s.zone == "DE-MUC-01"]
    flagship_site = muc_res[0] if muc_res else sites[0]
    flagship = models.WorkOrder(
        site_id=flagship_site.id, source_channel="web",
        raw_text="Internet aus, rotes LOS-Licht am Glasfaser-Kästchen. Schon zum zweiten Mal diesen Monat.",
        status="received", created_at=now - timedelta(minutes=20),
    )
    db.add(flagship)
    wos.append(flagship)

    for _ in range(199):
        site = random.choice(sites)
        cat = random.choices(["fiber", "enterprise", "tower", "general"], weights=[40, 18, 14, 28])[0]
        raw = random.choice(RAW_TEMPLATES[cat])
        channel = random.choices(CHANNELS, weights=[40, 18, 18, 16, 8])[0]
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
    # Mass-outage cluster: 6 co-located alarms in DE-MUC-01 within ~90s.
    muc = [s for s in sites if s.zone == "DE-MUC-01"]
    target = muc[0] if muc else sites[0]
    for i in range(6):
        db.add(models.NetworkAlarm(
            alarm_type="FIBER_BREAK" if i == 0 else "LOS", zone="DE-MUC-01",
            site_id=target.id, raised_at=now - timedelta(seconds=90 - i * 12),
        ))
    # Co-timed customer complaints so the cluster surfaces as a linked incident
    # (the correlation worker writes parent_incident_id onto work orders).
    cluster_wos: list[models.WorkOrder] = []
    for j in range(3):
        wo = models.WorkOrder(
            site_id=target.id,
            source_channel="web" if j == 0 else ("ivr" if j == 1 else "chatbot"),
            raw_text="Internet aus, rotes LOS-Licht am Glasfaser-Kästchen." if j % 2 == 0 else "No internet, red light on the fibre box.",
            status="received",
            created_at=now - timedelta(seconds=80 - j * 15),
        )
        db.add(wo)
        cluster_wos.append(wo)
    # A couple of ordinary, unrelated alarms.
    for z, _, _ in random.sample(ZONES, 2):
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
