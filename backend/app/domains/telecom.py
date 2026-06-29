"""Telecom domain pack — the original FieldMind world (parity baseline).

These are the exact constants and stub-extraction rules that used to live inline in
scripts/seed.py and services/llm.py. Keeping `DOMAIN=telecom` must reproduce the
original demo and keep the whole test suite green.
"""
from __future__ import annotations

import random

from app.domains.base import DomainPack, ExtractRule

BRAND = {
    "name": "FieldMind",
    "tagline": "AI Dispatch",
    "domain_label": "Telecom",
    "zone_label": "Zone",
    "impact_title": "Network impact",
    "kpi_label": "Truck-roll savings",
    "asset_word": "network",
}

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

# Telecom accounts across the DE/FR service zones (shown in the Customer column).
CUSTOMER_NAMES = [
    "Berlin Stadtklinik", "Münchner Volksbank", "Charité Klinik", "Siemens Campus",
    "Allianz Office Berlin", "Munich Re HQ", "Sparkasse München", "Klinikum Rechts der Isar",
    "Hôpital Lyon Sud", "Banque de Paris", "Orange Business FR", "BNP Paribas Branch",
    "Galeries Lafayette IT", "Résidence Bellecour", "Résidence Part-Dieu",
    "Wohnpark Schwabing", "Wohnpark Neukölln", "Stadtwerke München",
    "Deutsche Telekom Enterprise", "Vodafone Node Berlin",
]

TIERS = ["healthcare", "emergency", "banking", "government", "enterprise", "premium", "standard"]
TIER_WEIGHTS = [5, 4, 8, 6, 12, 15, 50]
CRITICALITY = {
    "healthcare": 1.00, "emergency": 1.00, "banking": 0.85, "government": 0.75,
    "enterprise": 0.65, "premium": 0.55, "standard": 0.40,
}
SLA_MATRIX = {"P1": (240, 1440), "P2": (480, 2160), "P3": (1440, 4320), "P4": (2880, 8640)}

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

ASSET_TYPES = [
    [{"type": "ONT", "model": "XG-440"}],
    [{"type": "OLT", "model": "GPON-16"}],
    [{"type": "MPLS_PE", "model": "ASR-9k"}],
    [{"type": "TOWER", "model": "5G-RRU"}],
]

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

WO_CATEGORIES = [("fiber", 40), ("enterprise", 18), ("tower", 14), ("general", 28)]
CHANNELS = [("web", 40), ("ivr", 18), ("email", 18), ("chatbot", 16), ("noc", 8)]
TECH_CATEGORIES = [("fiber", 40), ("enterprise", 18), ("tower", 14), ("general", 18), ("core", 5), ("power", 5)]
CRITICAL_NODE_PROB = 0.18


def _magnitude(tier: str, critical_node: bool) -> int:
    d = random.randint(1, 5) if tier in ("standard", "premium") else random.randint(40, 600)
    if critical_node:
        d = max(d, random.randint(200, 900))
    return d


_STREETS = [
    "Hauptstraße", "Bahnhofstraße", "Lindenallee", "Schillerstraße", "Goethestraße",
    "Rue de la Paix", "Avenue Victor Hugo", "Rue Lafayette", "Boulevard Haussmann",
]


def _address() -> str:
    return f"{random.randint(1, 180)} {random.choice(_STREETS)}"


# --- Stub extraction rules (mirror the original _stub_extract branches) ------
RULES = [
    ExtractRule(
        keywords=("los", "rotes licht", "rotes los", "red light", "lumière rouge", "voyant rouge"),
        issue={"value": "Connectivity – FTTH LOS Fault", "taxonomy_id": "CONN.OPT.LOS", "confidence": 0.94},
        causes=[{"value": "Fibre break", "confidence": 0.55},
                {"value": "ONT optical failure", "confidence": 0.30},
                {"value": "Power failure", "confidence": 0.15}],
        skills=[{"code": "FTTH_CERTIFIED", "confidence": 0.95}, {"code": "OTDR", "confidence": 0.88}],
        parts=[{"code": "FPC-SC-2M", "confidence": 0.85}, {"code": "ONT-XG-440", "confidence": 0.72}],
        priority={"value": "P1", "confidence": 0.90, "drivers": ["full_outage", "repeat_fault_30d", "residential"]},
        duration={"value": 105, "range": [90, 120], "confidence": 0.79},
        revenue_rule="downstream100_or_backhaul",
    ),
    ExtractRule(
        keywords=("mpls", "sd-wan", "sdwan", "enterprise circuit", "bgp", "leased line"),
        issue={"value": "Enterprise – MPLS Circuit Down", "taxonomy_id": "ENT.MPLS.DOWN", "confidence": 0.88},
        causes=[{"value": "PE router port failure", "confidence": 0.50},
                {"value": "Last-mile fibre fault", "confidence": 0.35},
                {"value": "Config / BGP session drop", "confidence": 0.15}],
        skills=[{"code": "MPLS", "confidence": 0.92}, {"code": "ENTERPRISE_ROUTING", "confidence": 0.80}],
        parts=[{"code": "SFP-10G-LR", "confidence": 0.70}],
        priority={"value": "P1", "confidence": 0.86, "drivers": ["enterprise_sla", "full_outage"]},
        duration={"value": 120, "range": [90, 180], "confidence": 0.72},
        revenue_rule="fixed:high",
    ),
    ExtractRule(
        keywords=("tower", "5g", "4g", "lte", "rf", "antenna", "site down"),
        issue={"value": "Mobile – Tower RF Degradation", "taxonomy_id": "MOB.RF.DEGRADE", "confidence": 0.83},
        causes=[{"value": "RF module fault", "confidence": 0.45},
                {"value": "Backhaul degradation", "confidence": 0.35},
                {"value": "Power/battery issue", "confidence": 0.20}],
        skills=[{"code": "TOWER_RF", "confidence": 0.90}, {"code": "NR_5G", "confidence": 0.75}],
        parts=[{"code": "RF-JUMPER-1M", "confidence": 0.60}],
        priority={"value": "P2", "confidence": 0.78, "drivers": ["partial_degradation", "backhaul_risk"]},
        duration={"value": 150, "range": [120, 240], "confidence": 0.68},
        revenue_rule="backhaul",
    ),
    ExtractRule(
        keywords=("slow", "langsam", "lent", "intermittent", "drops", "instabil"),
        issue={"value": "Broadband – Intermittent / Slow", "taxonomy_id": "BB.DEGRADE.SLOW", "confidence": 0.71},
        causes=[{"value": "Line attenuation / CPE", "confidence": 0.50},
                {"value": "Contention / upstream", "confidence": 0.30},
                {"value": "Wi-Fi local issue", "confidence": 0.20}],
        skills=[{"code": "CPE_CONFIG", "confidence": 0.80}, {"code": "INSTALL_RESIDENTIAL", "confidence": 0.65}],
        parts=[{"code": "CPE-RTR-AX", "confidence": 0.55}],
        priority={"value": "P3", "confidence": 0.70, "drivers": ["degraded_not_down"]},
        duration={"value": 75, "range": [45, 100], "confidence": 0.62},
        revenue_rule="fixed:low",
    ),
]

FALLBACK = ExtractRule(
    keywords=(),
    issue={"value": "General – Service Affecting (unclassified)", "taxonomy_id": "GEN.SVC.UNKNOWN", "confidence": 0.55},
    causes=[{"value": "Requires diagnosis on site", "confidence": 0.60},
            {"value": "CPE / local fault", "confidence": 0.40}],
    skills=[{"code": "INSTALL_RESIDENTIAL", "confidence": 0.60}],
    parts=[{"code": "CPE-RTR-AX", "confidence": 0.45}],
    priority={"value": "P3", "confidence": 0.58, "drivers": ["insufficient_detail"]},
    duration={"value": 90, "range": [60, 120], "confidence": 0.50},
    revenue_rule="fixed:low",
)


def _revenue(rule: str, downstream: int, backhaul: bool) -> str:
    if rule == "fixed:high":
        return "high"
    if rule == "fixed:low":
        return "low"
    if rule == "downstream100_or_backhaul":
        return "high" if (downstream > 100 or backhaul) else "medium"
    if rule == "backhaul":
        return "high" if backhaul else "medium"
    return "medium"


def impact_fn(extracted: dict, ctx: dict) -> dict:
    downstream = int(ctx.get("downstream_customers", 1))
    backhaul = bool(ctx.get("is_backhaul", False))
    revenue = _revenue(extracted.get("_revenue_rule", "fixed:low"), downstream, backhaul)
    enterprise = max(0, downstream // 25) if revenue != "low" else 0
    network_impact = {
        "estimated_customers_affected": downstream,
        "enterprise_customers": enterprise,
        "tower_backhaul_impacted": backhaul,
        "revenue_risk": revenue,
    }
    impact = {
        "headline": f"≈{downstream} customers affected",
        "severity": revenue,
        "factors": [
            {"label": "Customers affected", "value": str(downstream)},
            {"label": "Enterprise", "value": str(enterprise)},
            {"label": "Backhaul", "value": "yes" if backhaul else "no"},
            {"label": "Revenue risk", "value": revenue.upper()},
        ],
    }
    return {"impact": impact, "network_impact": network_impact}


PACK = DomainPack(
    key="telecom",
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
    generic_van_part="CPE-RTR-AX",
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
        "zone": "DE-MUC-01",
        "customer": "Berlin Stadtklinik",
        "raw_text": "Internet aus, rotes LOS-Licht am Glasfaser-Kästchen. Schon zum zweiten Mal diesen Monat.",
    },
    emergency={
        "raw_text": "P1 EMERGENCY: enterprise banking circuit down, full outage, rotes LOS-Licht reported.",
        "sla_target": {"response_mins": 60, "restore_mins": 120},
        "tier": "banking",
    },
    outage_cluster={
        "zone": "DE-MUC-01",
        "primary_alarm": "FIBER_BREAK",
        "secondary_alarm": "LOS",
        "raw_texts": [
            "Internet aus, rotes LOS-Licht am Glasfaser-Kästchen.",
            "No internet, red light on the fibre box.",
        ],
    },
    lang_default="de-DE",
)
