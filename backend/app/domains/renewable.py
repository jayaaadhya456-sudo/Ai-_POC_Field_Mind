"""Renewable-energy domain pack — Vena Group (solar / wind / BESS / transformer).

Work orders originate from SCADA alarms on plant assets; impact is generation loss
(kW at risk); one equipment failure fires several consequential alarms that the
correlation worker collapses into a single incident. Priority stays P1..P4 internally
(P1 = "Critical") so SLA lookup, scoring and the UI priority pill are unchanged.
"""
from __future__ import annotations

import random

from app.domains.base import DomainPack, ExtractRule

BRAND = {
    "name": "FieldMind",
    "tagline": "Renewable Ops AI",
    "domain_label": "Renewable Energy",
    "zone_label": "Plant",
    "impact_title": "Generation impact",
    "kpi_label": "Generation-loss avoided",
    "asset_word": "plant",
}

SKILLS = [
    ("PV_MODULES", "Solar PV Modules", "solar"),
    ("STRING_COMBINER", "String Combiner / SCB", "solar"),
    ("DCDB", "DC Distribution", "solar"),
    ("INVERTER_CERT", "Inverter Certified", "inverter"),
    ("GRID_TIE", "Grid-Tie Sync", "inverter"),
    ("HV_TRANSFORMER", "HV Transformer", "transformer"),
    ("OIL_TESTING", "Transformer Oil Testing", "transformer"),
    ("BMS_CERT", "Battery BMS Certified", "bess"),
    ("BATTERY_DC", "Battery / DC Systems", "bess"),
    ("FIRE_SAFETY", "Fire & Safety", "bess"),
    ("SCADA_OPS", "SCADA Operations", "scada"),
    ("PLC_RTU", "PLC / RTU", "scada"),
    ("TURBINE_MECH", "Turbine Mechanical", "wind"),
    ("BLADE_PITCH", "Blade Pitch / Yaw", "wind"),
]

PARTS = [
    ("COOLING-FAN-INV", "Inverter Cooling Fan", "inverter"),
    ("TEMP-SENSOR", "Temperature Sensor", "inverter"),
    ("IGBT-MODULE", "IGBT Power Module", "inverter"),
    ("DC-FUSE", "DC String Fuse", "solar"),
    ("PV-CONNECTOR", "MC4 PV Connector", "solar"),
    ("SCB-CARD", "Combiner Monitor Card", "solar"),
    ("TX-OIL-FILTER", "Transformer Oil Filter", "transformer"),
    ("BUCHHOLZ-RELAY", "Buchholz Relay", "transformer"),
    ("BMS-CARD", "BMS Controller Card", "bess"),
    ("COOLANT-PUMP", "Battery Coolant Pump", "bess"),
    ("SCADA-RTU", "SCADA RTU Unit", "scada"),
    ("TURBINE-BRAKE", "Turbine Brake Pad", "wind"),
    ("PITCH-MOTOR", "Blade Pitch Motor", "wind"),
]

# Vena plants / renewable assets (shown in the Customer column).
CUSTOMER_NAMES = [
    "Vena Solar APAC-01", "Vena Solar Tamil Nadu", "Vena Wind Farm Coimbatore",
    "Vena BESS Hub Hyderabad", "Vena Hybrid Plant Gujarat", "Vena Solar Rajasthan",
    "Vena Wind Farm Satara", "Vena Solar Karnataka", "Vena Solar Andhra-01",
    "Vena BESS Bengaluru", "Vena Solar Maharashtra", "Vena Wind Kanyakumari",
    "Vena Solar Telangana", "Vena Hybrid Kutch", "Vena Solar APAC-05",
    "Vena Floating Solar Kerala", "Vena Grid Substation North", "Vena Solar Punjab",
    "Vena Wind Farm Jaisalmer", "Vena Solar Madhya Pradesh",
]

# In renewable, "customer" = plant / asset owner; tier = plant criticality.
TIERS = ["grid_critical", "utility", "commercial", "standard"]
TIER_WEIGHTS = [10, 25, 30, 35]
CRITICALITY = {"grid_critical": 1.00, "utility": 0.80, "commercial": 0.60, "standard": 0.40}
# P1=Critical, P2=High, P3=Medium, P4=Low (minutes). Critical restore = 4h.
SLA_MATRIX = {"P1": (60, 240), "P2": (120, 480), "P3": (480, 1440), "P4": (1440, 4320)}

ZONES = [
    ("SOLAR-APAC-01", 13.082, 80.270),    # Chennai region
    ("WIND-APAC-02", 11.000, 77.000),     # Tamil Nadu wind belt
    ("BESS-APAC-03", 17.385, 78.486),     # Hyderabad
    ("HYBRID-APAC-04", 22.572, 88.363),   # Kolkata
    ("SOLAR-APAC-05", 12.971, 77.594),    # Bengaluru
]

CATEGORY_SKILLS = {
    "solar": ["PV_MODULES", "STRING_COMBINER", "DCDB"],
    "inverter": ["INVERTER_CERT", "GRID_TIE"],
    "transformer": ["HV_TRANSFORMER", "OIL_TESTING"],
    "bess": ["BMS_CERT", "BATTERY_DC", "FIRE_SAFETY"],
    "scada": ["SCADA_OPS", "PLC_RTU"],
    "wind": ["TURBINE_MECH", "BLADE_PITCH"],
}
CATEGORY_PARTS = {
    "solar": ["DC-FUSE", "PV-CONNECTOR", "SCB-CARD"],
    "inverter": ["COOLING-FAN-INV", "TEMP-SENSOR", "IGBT-MODULE"],
    "transformer": ["TX-OIL-FILTER", "BUCHHOLZ-RELAY"],
    "bess": ["BMS-CARD", "COOLANT-PUMP"],
    "scada": ["SCADA-RTU"],
    "wind": ["TURBINE-BRAKE", "PITCH-MOTOR"],
}

ASSET_TYPES = [
    [{"type": "INVERTER", "model": "SG-3125"}],
    [{"type": "TRANSFORMER", "model": "33kV-50MVA"}],
    [{"type": "BESS", "model": "LFP-2MWh"}],
    [{"type": "STRING_COMBINER", "model": "SCB-24"}],
    [{"type": "WIND_TURBINE", "model": "V150-4.2MW"}],
]

RAW_TEMPLATES = {
    "inverter": [
        "Inverter INV-102 high temperature shutdown at 102°C, fan fault suspected.",
        "Grid-tie inverter overheating, internal temp 98°C, output power dropped.",
        "Inverter INV-24 offline, communication failure, generation lost.",
    ],
    "transformer": [
        "Transformer oil temperature high, Buchholz relay operated, export at risk.",
        "Differential protection trip on main transformer, plant export stopped.",
    ],
    "bess": [
        "BESS cell over temperature, cooling system failure, thermal risk.",
        "Battery fire detection alarm in container B2, evacuate and isolate.",
        "Battery module voltage imbalance with communication failure.",
    ],
    "solar": [
        "String combiner SCB-12 low generation, suspected DC fuse failure.",
        "PV string underperforming, current imbalance on combiner box.",
    ],
    "wind": [
        "Wind turbine WT-7 high vibration, gearbox temperature alarm.",
        "Blade pitch failure with yaw error on turbine, generation reduced.",
    ],
    "scada": [
        "SCADA communication failure on RTU, asset status unknown.",
    ],
}

WO_CATEGORIES = [("inverter", 32), ("solar", 24), ("bess", 14), ("transformer", 12), ("wind", 12), ("scada", 6)]
CHANNELS = [("scada", 55), ("email", 15), ("phone", 15), ("mobile", 15)]
TECH_CATEGORIES = [("inverter", 30), ("solar", 22), ("bess", 14), ("scada", 12), ("transformer", 12), ("wind", 10)]
CRITICAL_NODE_PROB = 0.25


def _magnitude(tier: str, critical_node: bool) -> int:
    """Generation at risk (~kW) — bigger for grid/utility plants and critical nodes."""
    base = random.randint(50, 400) if tier in ("standard", "commercial") else random.randint(400, 2500)
    if critical_node:
        base = max(base, random.randint(2000, 6000))
    return base


_AREAS = [
    "Solar Park Rd, Pavagada KA", "MIDC Phase 2, Pune MH", "Sector 5, Jaisalmer RJ",
    "Industrial Area, Hyderabad TS", "NH-44, Tiruchirappalli TN", "Wind Belt, Coimbatore TN",
    "Survey Rd, Bhuj GJ", "Solar Zone, Bhadla RJ", "Renewable Park, Kurnool AP",
]


def _address() -> str:
    return f"Plot {random.randint(1, 120)}, {random.choice(_AREAS)}"


RULES = [
    # BESS first (most specific nouns) so "cell over temperature" is not caught by inverter temp.
    ExtractRule(
        keywords=("bess", "battery", "cell", "fire", "thermal", "cooling"),
        issue={"value": "BESS – Thermal / Fire Event", "taxonomy_id": "BESS.THERMAL", "confidence": 0.92},
        causes=[{"value": "Cell thermal runaway", "confidence": 0.50},
                {"value": "Cooling system failure", "confidence": 0.35},
                {"value": "BMS fault", "confidence": 0.15}],
        skills=[{"code": "BMS_CERT", "confidence": 0.93}, {"code": "FIRE_SAFETY", "confidence": 0.85}],
        parts=[{"code": "BMS-CARD", "confidence": 0.70}, {"code": "COOLANT-PUMP", "confidence": 0.60}],
        priority={"value": "P1", "confidence": 0.90, "drivers": ["safety_risk", "generation_loss", "critical_asset"]},
        duration={"value": 150, "range": [120, 240], "confidence": 0.70},
        revenue_rule="by_priority",
    ),
    ExtractRule(
        keywords=("transformer", "oil", "buchholz", "differential", "winding"),
        issue={"value": "Transformer – Protection Trip", "taxonomy_id": "TX.PROT.TRIP", "confidence": 0.90},
        causes=[{"value": "Winding / insulation fault", "confidence": 0.45},
                {"value": "Oil degradation / overheat", "confidence": 0.35},
                {"value": "Overcurrent / overload", "confidence": 0.20}],
        skills=[{"code": "HV_TRANSFORMER", "confidence": 0.94}, {"code": "OIL_TESTING", "confidence": 0.80}],
        parts=[{"code": "TX-OIL-FILTER", "confidence": 0.70}, {"code": "BUCHHOLZ-RELAY", "confidence": 0.60}],
        priority={"value": "P1", "confidence": 0.88, "drivers": ["grid_export_stopped", "critical_asset"]},
        duration={"value": 240, "range": [180, 360], "confidence": 0.70},
        revenue_rule="by_priority",
    ),
    ExtractRule(
        keywords=("high temperature", "overheat", "temperature shutdown", "102", "98", "fan fault", "igbt"),
        issue={"value": "Inverter – High-Temperature Shutdown", "taxonomy_id": "INV.TEMP.TRIP", "confidence": 0.94},
        causes=[{"value": "Cooling fan failure", "confidence": 0.55},
                {"value": "Air-filter / cooling blockage", "confidence": 0.30},
                {"value": "DC input fault", "confidence": 0.15}],
        skills=[{"code": "INVERTER_CERT", "confidence": 0.95}, {"code": "GRID_TIE", "confidence": 0.85}],
        parts=[{"code": "COOLING-FAN-INV", "confidence": 0.85}, {"code": "TEMP-SENSOR", "confidence": 0.72}],
        priority={"value": "P1", "confidence": 0.90, "drivers": ["generation_loss", "grid_export_risk", "critical_asset"]},
        duration={"value": 120, "range": [90, 180], "confidence": 0.79},
        revenue_rule="by_priority",
    ),
    ExtractRule(
        keywords=("inverter offline", "offline", "communication failure", "comms", "comm fail"),
        issue={"value": "Inverter – Offline / Comms Loss", "taxonomy_id": "INV.COMM.DOWN", "confidence": 0.86},
        causes=[{"value": "Comms module fault", "confidence": 0.45},
                {"value": "Auxiliary power supply", "confidence": 0.35},
                {"value": "Network / RTU fault", "confidence": 0.20}],
        skills=[{"code": "INVERTER_CERT", "confidence": 0.90}, {"code": "SCADA_OPS", "confidence": 0.72}],
        parts=[{"code": "SCADA-RTU", "confidence": 0.55}],
        priority={"value": "P2", "confidence": 0.82, "drivers": ["generation_loss", "comms_loss"]},
        duration={"value": 90, "range": [60, 120], "confidence": 0.72},
        revenue_rule="by_priority",
    ),
    ExtractRule(
        keywords=("turbine", "blade", "gearbox", "yaw", "vibration", "pitch"),
        issue={"value": "Wind – Turbine Fault", "taxonomy_id": "WIND.TURB.FAULT", "confidence": 0.80},
        causes=[{"value": "Gearbox / bearing wear", "confidence": 0.45},
                {"value": "Pitch / yaw system", "confidence": 0.35},
                {"value": "Hydraulic / brake", "confidence": 0.20}],
        skills=[{"code": "TURBINE_MECH", "confidence": 0.90}, {"code": "BLADE_PITCH", "confidence": 0.75}],
        parts=[{"code": "TURBINE-BRAKE", "confidence": 0.60}, {"code": "PITCH-MOTOR", "confidence": 0.55}],
        priority={"value": "P2", "confidence": 0.78, "drivers": ["generation_loss", "mechanical"]},
        duration={"value": 240, "range": [180, 360], "confidence": 0.66},
        revenue_rule="by_priority",
    ),
    ExtractRule(
        keywords=("string", "combiner", "scb", "low generation", "underperform", "dc fuse", "pv"),
        issue={"value": "Solar – String / Low-Generation Fault", "taxonomy_id": "PV.GEN.LOW", "confidence": 0.74},
        causes=[{"value": "DC string fuse failure", "confidence": 0.50},
                {"value": "Connector / cabling fault", "confidence": 0.30},
                {"value": "Module soiling / degradation", "confidence": 0.20}],
        skills=[{"code": "PV_MODULES", "confidence": 0.80}, {"code": "STRING_COMBINER", "confidence": 0.70}],
        parts=[{"code": "DC-FUSE", "confidence": 0.60}, {"code": "PV-CONNECTOR", "confidence": 0.50}],
        priority={"value": "P3", "confidence": 0.71, "drivers": ["partial_generation_loss"]},
        duration={"value": 90, "range": [60, 150], "confidence": 0.62},
        revenue_rule="by_priority",
    ),
]

FALLBACK = ExtractRule(
    keywords=(),
    issue={"value": "General – SCADA Alarm (unclassified)", "taxonomy_id": "GEN.SCADA.UNKNOWN", "confidence": 0.55},
    causes=[{"value": "Requires on-site diagnosis", "confidence": 0.60},
            {"value": "Comms / sensor fault", "confidence": 0.40}],
    skills=[{"code": "SCADA_OPS", "confidence": 0.60}],
    parts=[{"code": "SCADA-RTU", "confidence": 0.45}],
    priority={"value": "P3", "confidence": 0.58, "drivers": ["insufficient_detail"]},
    duration={"value": 90, "range": [60, 120], "confidence": 0.50},
    revenue_rule="by_priority",
)


def impact_fn(extracted: dict, ctx: dict) -> dict:
    kw = int(ctx.get("downstream_customers", 1))       # reused as kW / generation magnitude
    grid_node = bool(ctx.get("is_backhaul", False))    # grid-export / critical node
    pri = extracted["priority"]["value"]
    severity = {"P1": "high", "P2": "high", "P3": "medium", "P4": "low"}.get(pri, "medium")
    revenue = "high" if (pri in ("P1", "P2") or grid_node) else ("medium" if pri == "P3" else "low")
    asset = extracted["issue_type"]["value"]
    impact = {
        "headline": f"≈{kw} kW generation at risk",
        "severity": severity,
        "factors": [
            {"label": "Generation at risk", "value": f"{kw} kW"},
            {"label": "Asset", "value": asset},
            {"label": "Grid export", "value": "impacted" if grid_node else "normal"},
            {"label": "Revenue risk", "value": revenue.upper()},
        ],
    }
    network_impact = {
        "estimated_customers_affected": kw,
        "enterprise_customers": 0,
        "tower_backhaul_impacted": grid_node,
        "revenue_risk": revenue,
    }
    return {"impact": impact, "network_impact": network_impact}


PACK = DomainPack(
    key="renewable",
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
    generic_van_part="SCADA-RTU",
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
        "zone": "SOLAR-APAC-01",
        "customer": "Vena Solar APAC-01",
        "raw_text": "Inverter INV-102 high temperature shutdown at 102°C, fan fault, generation dropping fast.",
    },
    emergency={
        "raw_text": "CRITICAL: Transformer differential protection trip, plant export stopped, oil temperature high.",
        "sla_target": {"response_mins": 60, "restore_mins": 240},
        "tier": "grid_critical",
    },
    outage_cluster={
        "zone": "SOLAR-APAC-01",
        "primary_alarm": "INVERTER_HIGH_TEMP",
        "secondary_alarm": "FAN_FAILURE",
        "raw_texts": [
            "Inverter INV-102 high temperature shutdown at 102°C.",
            "Fan failure on inverter INV-102, output power zero.",
        ],
    },
    lang_default="en-GB",
)
