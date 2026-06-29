"""Facilities-management domain pack — Alghanim (HVAC / MEP / BMS / life-safety).

Work orders arrive from the helpdesk / CAFM / BMS for buildings (hospitals,
cultural centres, showrooms, commercial towers). Impact is occupants affected /
life-safety / building criticality. Priority stays P1..P4 internally (P1 =
"Critical") so SLA lookup, scoring and the UI priority pill are unchanged.
"""
from __future__ import annotations

import random

from app.domains.base import DomainPack, ExtractRule

BRAND = {
    "name": "FieldMind",
    "tagline": "Facilities AI",
    "domain_label": "Facility Management",
    "zone_label": "Building",
    "impact_title": "Service impact",
    "kpi_label": "Callout cost saved",
    "asset_word": "building",
}

SKILLS = [
    ("HVAC_CERTIFIED", "HVAC Certified", "hvac"),
    ("CHILLER_TECH", "Chiller Technician", "hvac"),
    ("AHU_VAV", "AHU / VAV", "hvac"),
    ("REFRIGERATION", "Refrigeration", "hvac"),
    ("ELECTRICAL_LV", "LV Electrical", "electrical"),
    ("ELECTRICAL_HV", "HV Electrical", "electrical"),
    ("GENERATOR_UPS", "Generator / UPS", "electrical"),
    ("PLUMBING", "Plumbing", "plumbing"),
    ("DRAINAGE", "Drainage", "plumbing"),
    ("PUMP_SYSTEMS", "Pump Systems", "plumbing"),
    ("BMS_CONTROLS", "BMS Controls", "bms"),
    ("BMS_INTEGRATION", "BMS Integration", "bms"),
    ("FIRE_ALARM", "Fire Alarm Systems", "fire"),
    ("FIRE_SUPPRESSION", "Fire Suppression", "fire"),
    ("LIFE_SAFETY", "Life Safety", "fire"),
    ("LIFTS_ESCALATORS", "Lifts & Escalators", "mechanical"),
    ("MECHANICAL", "General Mechanical", "mechanical"),
]

PARTS = [
    ("COMPRESSOR", "HVAC Compressor", "hvac"),
    ("HVAC-FILTER", "AHU Filter Set", "hvac"),
    ("THERMOSTAT", "Digital Thermostat", "hvac"),
    ("REFRIGERANT-R410", "Refrigerant R410A", "hvac"),
    ("BREAKER-MCCB", "MCCB Breaker", "electrical"),
    ("CONTACTOR", "Power Contactor", "electrical"),
    ("UPS-BATTERY", "UPS Battery", "electrical"),
    ("PUMP-SEAL", "Pump Mechanical Seal", "plumbing"),
    ("VALVE-DN50", "Isolation Valve DN50", "plumbing"),
    ("PIPE-FITTING", "Pipe Fitting Kit", "plumbing"),
    ("BMS-CONTROLLER", "BMS Controller", "bms"),
    ("BMS-SENSOR", "BMS Field Sensor", "bms"),
    ("SMOKE-DETECTOR", "Smoke Detector", "fire"),
    ("FIRE-PANEL-CARD", "Fire Panel Loop Card", "fire"),
    ("SPRINKLER-HEAD", "Sprinkler Head", "fire"),
    ("LIFT-CONTACTOR", "Lift Contactor", "mechanical"),
    ("DRIVE-BELT", "Escalator Drive Belt", "mechanical"),
    ("CONSUMABLES-KIT", "General Consumables Kit", "general"),
]

# Real / plausible Alghanim-managed Kuwait facilities (shown in the Customer column).
CUSTOMER_NAMES = [
    "Al Razi Hospital", "Sheikh Abdullah Al Salem Cultural Centre", "The Avenues Mall",
    "Audi Showroom Al Rai", "Jaber Al-Ahmad Hospital", "360 Mall", "Arraya Tower",
    "Al Hamra Tower", "Kuwait National Museum", "Salmiya Medical Center", "Gulf Bank HQ",
    "NBK Head Office", "Symphony Style Mall", "Marina Mall", "Kuwait University Campus",
    "Crowne Plaza Kuwait", "Four Points Sheraton", "Al Shaheed Park", "Boulevard Mall",
    "Ministries Complex", "Dasman Diabetes Institute", "Kuwait Stock Exchange",
    "Sabah Al-Salem Stadium", "Hilton Kuwait Resort",
]

# "customer" = building / facility owner; tier = building criticality.
TIERS = ["hospital", "data_center", "cultural_centre", "commercial", "retail", "residential"]
TIER_WEIGHTS = [8, 6, 8, 30, 25, 23]
CRITICALITY = {
    "hospital": 1.00, "data_center": 0.92, "cultural_centre": 0.80,
    "commercial": 0.62, "retail": 0.50, "residential": 0.40,
}
# P1=Critical, P2=High, P3=Medium, P4=Low (minutes). Critical response = 30m.
SLA_MATRIX = {"P1": (30, 240), "P2": (120, 480), "P3": (480, 1440), "P4": (1440, 2880)}

ZONES = [
    ("KW-HOSP-RAZI", 29.323, 47.985),    # Al Razi Hospital
    ("KW-CC-SAASC", 29.357, 48.000),     # Sheikh Abdullah Al Salem Cultural Centre
    ("KW-SHOW-AUDI", 29.300, 48.050),    # Audi Showroom
    ("KW-COML-01", 29.378, 47.990),      # Commercial tower
    ("KW-INFRA-01", 29.340, 47.950),     # Public infrastructure
]

CATEGORY_SKILLS = {
    "hvac": ["HVAC_CERTIFIED", "CHILLER_TECH", "AHU_VAV", "REFRIGERATION"],
    "electrical": ["ELECTRICAL_LV", "ELECTRICAL_HV", "GENERATOR_UPS"],
    "plumbing": ["PLUMBING", "DRAINAGE", "PUMP_SYSTEMS"],
    "bms": ["BMS_CONTROLS", "BMS_INTEGRATION"],
    "fire": ["FIRE_ALARM", "FIRE_SUPPRESSION", "LIFE_SAFETY"],
    "mechanical": ["LIFTS_ESCALATORS", "MECHANICAL"],
}
CATEGORY_PARTS = {
    "hvac": ["COMPRESSOR", "HVAC-FILTER", "THERMOSTAT", "REFRIGERANT-R410"],
    "electrical": ["BREAKER-MCCB", "CONTACTOR", "UPS-BATTERY"],
    "plumbing": ["PUMP-SEAL", "VALVE-DN50", "PIPE-FITTING"],
    "bms": ["BMS-CONTROLLER", "BMS-SENSOR"],
    "fire": ["SMOKE-DETECTOR", "FIRE-PANEL-CARD", "SPRINKLER-HEAD"],
    "mechanical": ["LIFT-CONTACTOR", "DRIVE-BELT"],
}

ASSET_TYPES = [
    [{"type": "CHILLER", "model": "YORK-500RT"}],
    [{"type": "AHU", "model": "AHU-20"}],
    [{"type": "SWITCHGEAR", "model": "LV-PANEL"}],
    [{"type": "FIRE_PANEL", "model": "FP-2000"}],
    [{"type": "BMS", "model": "DESIGO-CC"}],
    [{"type": "LIFT", "model": "OTIS-GEN2"}],
]

RAW_TEMPLATES = {
    "hvac": [
        "AC not cooling in Ward 3, temperature rising, patients affected.",
        "Chiller tripped on high pressure, AHU offline, no cooling on level 4.",
        "No air conditioning in the main hall, thermostat unresponsive.",
    ],
    "electrical": [
        "Power outage on level 2, main breaker tripped.",
        "Generator failed to start on mains failure.",
        "UPS on battery, utility power lost in the server room.",
    ],
    "plumbing": [
        "Water leak in basement, transfer pump not running.",
        "Blocked drainage on ground-floor washrooms.",
        "Low water pressure across the building.",
    ],
    "bms": [
        "BMS controller offline, no HVAC scheduling building-wide.",
        "BMS alarms flooding, sensor values frozen.",
    ],
    "fire": [
        "Fire alarm panel fault, zone 4 in trouble.",
        "Smoke detector activation in the car park, investigate.",
        "Sprinkler system low-pressure alarm.",
    ],
    "mechanical": [
        "Lift stuck between floors, passengers evacuated.",
        "Escalator stopped, safety brake engaged.",
    ],
}

WO_CATEGORIES = [("hvac", 38), ("electrical", 18), ("plumbing", 14), ("fire", 12), ("bms", 10), ("mechanical", 8)]
CHANNELS = [("helpdesk", 35), ("cafm", 25), ("phone", 18), ("email", 14), ("bms", 8)]
TECH_CATEGORIES = [("hvac", 35), ("electrical", 20), ("plumbing", 14), ("fire", 12), ("bms", 10), ("mechanical", 9)]
CRITICAL_NODE_PROB = 0.20


def _magnitude(tier: str, critical_node: bool) -> int:
    """Occupants affected — bigger for hospitals/cultural centres and critical buildings."""
    base = random.randint(5, 60) if tier in ("residential", "retail") else random.randint(50, 800)
    if critical_node:
        base = max(base, random.randint(500, 3000))
    return base


_AREAS = [
    "Salmiya", "Hawalli", "Sharq, Kuwait City", "Jabriya", "Salwa", "Al Rai",
    "Farwaniya", "Mangaf", "Fahaheel", "Mishref", "Bneid Al Qar",
]


def _address() -> str:
    return f"Block {random.randint(1, 12)}, Street {random.randint(1, 40)}, {random.choice(_AREAS)}"


RULES = [
    ExtractRule(
        keywords=("fire", "smoke", "sprinkler", "suppression", "evacuat"),
        issue={"value": "Fire & Life-Safety Alarm", "taxonomy_id": "FIRE.LS.ALARM", "confidence": 0.93},
        causes=[{"value": "Detector activation / smoke", "confidence": 0.50},
                {"value": "Panel / loop fault", "confidence": 0.30},
                {"value": "Sprinkler pressure fault", "confidence": 0.20}],
        skills=[{"code": "FIRE_ALARM", "confidence": 0.94}, {"code": "LIFE_SAFETY", "confidence": 0.88}],
        parts=[{"code": "SMOKE-DETECTOR", "confidence": 0.70}, {"code": "FIRE-PANEL-CARD", "confidence": 0.60}],
        priority={"value": "P1", "confidence": 0.92, "drivers": ["life_safety", "occupant_risk"]},
        duration={"value": 90, "range": [60, 150], "confidence": 0.80},
        revenue_rule="by_priority",
    ),
    ExtractRule(
        keywords=("lift", "elevator", "escalator", "stuck", "entrapment", "trapped", "passengers"),
        issue={"value": "Vertical Transport – Entrapment / Stop", "taxonomy_id": "LIFT.STOP", "confidence": 0.90},
        causes=[{"value": "Controller / drive fault", "confidence": 0.45},
                {"value": "Safety brake / door system", "confidence": 0.35},
                {"value": "Power supply", "confidence": 0.20}],
        skills=[{"code": "LIFTS_ESCALATORS", "confidence": 0.92}, {"code": "MECHANICAL", "confidence": 0.75}],
        parts=[{"code": "LIFT-CONTACTOR", "confidence": 0.65}],
        priority={"value": "P1", "confidence": 0.88, "drivers": ["occupant_safety", "entrapment"]},
        duration={"value": 90, "range": [45, 120], "confidence": 0.75},
        revenue_rule="by_priority",
    ),
    ExtractRule(
        keywords=("not cooling", "no cooling", "ac ", "air condition", "chiller", "ahu", "temperature rising", "hvac"),
        issue={"value": "HVAC – Cooling Failure", "taxonomy_id": "HVAC.COOL.FAIL", "confidence": 0.92},
        causes=[{"value": "Chiller / compressor fault", "confidence": 0.50},
                {"value": "AHU / VAV failure", "confidence": 0.30},
                {"value": "Refrigerant / sensor", "confidence": 0.20}],
        skills=[{"code": "HVAC_CERTIFIED", "confidence": 0.95}, {"code": "CHILLER_TECH", "confidence": 0.85}],
        parts=[{"code": "COMPRESSOR", "confidence": 0.80}, {"code": "HVAC-FILTER", "confidence": 0.70}],
        priority={"value": "P1", "confidence": 0.90, "drivers": ["occupant_comfort", "heat_risk", "critical_building"]},
        duration={"value": 120, "range": [90, 180], "confidence": 0.79},
        revenue_rule="by_priority",
    ),
    ExtractRule(
        keywords=("power outage", "breaker", "generator", "ups", "no power", "electrical", "mains failure"),
        issue={"value": "Electrical – Power Failure", "taxonomy_id": "ELEC.POWER.FAIL", "confidence": 0.88},
        causes=[{"value": "Breaker / MCCB trip", "confidence": 0.45},
                {"value": "Generator / changeover fault", "confidence": 0.35},
                {"value": "Utility supply loss", "confidence": 0.20}],
        skills=[{"code": "ELECTRICAL_LV", "confidence": 0.92}, {"code": "GENERATOR_UPS", "confidence": 0.80}],
        parts=[{"code": "BREAKER-MCCB", "confidence": 0.70}, {"code": "UPS-BATTERY", "confidence": 0.60}],
        priority={"value": "P1", "confidence": 0.86, "drivers": ["power_loss", "occupant_impact"]},
        duration={"value": 120, "range": [90, 180], "confidence": 0.75},
        revenue_rule="by_priority",
    ),
    ExtractRule(
        keywords=("water leak", "leak", "drainage", "blocked", "pump", "water pressure", "plumbing", "flood"),
        issue={"value": "Plumbing – Leak / Drainage", "taxonomy_id": "PLUMB.LEAK", "confidence": 0.80},
        causes=[{"value": "Pump / seal failure", "confidence": 0.45},
                {"value": "Blockage", "confidence": 0.35},
                {"value": "Pipe / valve fault", "confidence": 0.20}],
        skills=[{"code": "PLUMBING", "confidence": 0.88}, {"code": "PUMP_SYSTEMS", "confidence": 0.72}],
        parts=[{"code": "PUMP-SEAL", "confidence": 0.60}, {"code": "VALVE-DN50", "confidence": 0.50}],
        priority={"value": "P2", "confidence": 0.78, "drivers": ["property_damage_risk"]},
        duration={"value": 90, "range": [60, 150], "confidence": 0.68},
        revenue_rule="by_priority",
    ),
    ExtractRule(
        keywords=("bms", "controller offline", "building management", "sensor", "scheduling"),
        issue={"value": "BMS – Controls Fault", "taxonomy_id": "BMS.CTRL.FAULT", "confidence": 0.78},
        causes=[{"value": "Controller fault", "confidence": 0.45},
                {"value": "Network / integration", "confidence": 0.35},
                {"value": "Field sensor fault", "confidence": 0.20}],
        skills=[{"code": "BMS_CONTROLS", "confidence": 0.86}],
        parts=[{"code": "BMS-CONTROLLER", "confidence": 0.55}, {"code": "BMS-SENSOR", "confidence": 0.45}],
        priority={"value": "P3", "confidence": 0.71, "drivers": ["monitoring_loss"]},
        duration={"value": 90, "range": [60, 120], "confidence": 0.66},
        revenue_rule="by_priority",
    ),
]

FALLBACK = ExtractRule(
    keywords=(),
    issue={"value": "General – Facilities Request", "taxonomy_id": "GEN.FM.UNKNOWN", "confidence": 0.55},
    causes=[{"value": "Requires site assessment", "confidence": 0.60},
            {"value": "Minor / cosmetic fault", "confidence": 0.40}],
    skills=[],
    parts=[{"code": "CONSUMABLES-KIT", "confidence": 0.40}],
    priority={"value": "P3", "confidence": 0.58, "drivers": ["insufficient_detail"]},
    duration={"value": 90, "range": [60, 120], "confidence": 0.50},
    revenue_rule="by_priority",
)


def impact_fn(extracted: dict, ctx: dict) -> dict:
    occupants = int(ctx.get("downstream_customers", 1))    # reused as occupants affected
    critical_building = bool(ctx.get("is_backhaul", False))  # life-safety / critical node
    tier = ctx.get("customer_tier", "commercial")
    pri = extracted["priority"]["value"]
    issue = extracted["issue_type"]["value"]
    life_safety = critical_building or (pri == "P1" and any(k in issue for k in ("Fire", "Entrapment", "Power")))
    severity = {"P1": "high", "P2": "high", "P3": "medium", "P4": "low"}.get(pri, "medium")
    risk = "high" if (pri in ("P1", "P2") or critical_building) else ("medium" if pri == "P3" else "low")
    impact = {
        "headline": f"≈{occupants} occupants affected",
        "severity": severity,
        "factors": [
            {"label": "Occupants affected", "value": str(occupants)},
            {"label": "Facility tier", "value": tier.replace("_", " ")},
            {"label": "Life safety", "value": "yes" if life_safety else "no"},
            {"label": "Service risk", "value": risk.upper()},
        ],
    }
    network_impact = {
        "estimated_customers_affected": occupants,
        "enterprise_customers": 0,
        "tower_backhaul_impacted": critical_building,
        "revenue_risk": risk,
    }
    return {"impact": impact, "network_impact": network_impact}


PACK = DomainPack(
    key="facilities",
    brand=BRAND,
    skills=SKILLS,
    parts=PARTS,
    customer_names=CUSTOMER_NAMES,
    tiers=TIERS,
    tier_weights=TIER_WEIGHTS,
    criticality=CRITICALITY,
    sla_matrix=SLA_MATRIX,
    zones=ZONES,
    category_skills=CATEGORY_SKILLS,
    category_parts=CATEGORY_PARTS,
    generic_van_part="CONSUMABLES-KIT",
    asset_types=ASSET_TYPES,
    raw_templates=RAW_TEMPLATES,
    wo_categories=WO_CATEGORIES,
    channels=CHANNELS,
    tech_categories=TECH_CATEGORIES,
    critical_node_prob=CRITICAL_NODE_PROB,
    magnitude_fn=_magnitude,
    address_fn=_address,
    extract_rules=RULES,
    fallback_rule=FALLBACK,
    impact_fn=impact_fn,
    flagship={
        "zone": "KW-HOSP-RAZI",
        "customer": "Al Razi Hospital",
        "raw_text": "AC not cooling in Ward 3, temperature rising fast, patients affected. Urgent.",
    },
    emergency={
        "raw_text": "EMERGENCY: Fire alarm panel activation in Tower B, smoke detected, evacuation in progress.",
        "sla_target": {"response_mins": 30, "restore_mins": 240},
        "tier": "hospital",
    },
    outage_cluster={
        "zone": "KW-HOSP-RAZI",
        "primary_alarm": "CHILLER_TRIP",
        "secondary_alarm": "HIGH_TEMP",
        "raw_texts": [
            "AC not cooling in Ward 3, chiller tripped.",
            "No cooling on level 4, temperature rising.",
        ],
    },
    lang_default="en-GB",
)
