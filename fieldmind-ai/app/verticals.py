"""Vertical packs — the same engine, industry-specific configuration (00-README, 10-POC §5).

Each pack defines its skill taxonomy, parts catalog, asset types, the issue taxonomy that
drives classification + requirement prediction, and SLA response/restore targets per priority.
The issue taxonomy doubles as (a) heuristic-NLU keyword rules and (b) the label space a trained
skill/parts classifier would learn.
"""
from __future__ import annotations

from dataclasses import dataclass, field

PRIORITIES = ["p1_critical", "p2_high", "p3_normal", "p4_low"]


@dataclass
class IssueType:
    category: str
    subtype: str
    keywords: list[str]
    skill_code: str
    min_level: int
    parts: list[str]              # part SKUs likely needed
    base_duration_min: int
    base_priority: str
    required_cert: str | None = None


@dataclass
class VerticalPack:
    key: str
    label: str
    skills: dict[str, str]                 # code -> name
    parts: dict[str, tuple[str, float]]    # sku -> (name, cost)
    asset_types: list[str]
    issues: list[IssueType]
    # SLA targets in minutes by priority: (response, onsite, restore)
    sla: dict[str, tuple[int, int, int]] = field(default_factory=dict)

    def find_issue(self, category: str, subtype: str | None = None) -> IssueType | None:
        for it in self.issues:
            if it.category == category and (subtype is None or it.subtype == subtype):
                return it
        for it in self.issues:
            if it.category == category:
                return it
        return None


_DEFAULT_SLA = {
    "p1_critical": (15, 120, 240),
    "p2_high": (30, 240, 480),
    "p3_normal": (60, 480, 1440),
    "p4_low": (120, 1440, 2880),
}


TELECOM = VerticalPack(
    key="telecom",
    label="Telecommunications / ISP",
    skills={
        "fiber_repair": "Fiber Repair & Splicing",
        "ont_install": "ONT / Modem Installation",
        "network_config": "Network Configuration",
        "copper_dsl": "Copper / DSL",
        "tower_rf": "Tower & RF",
    },
    parts={
        "ONT-200": ("Optical Network Terminal", 85.0),
        "FIBER-PATCH": ("Fiber Patch Cable", 8.0),
        "SPLICE-KIT": ("Fusion Splice Kit", 25.0),
        "ROUTER-AC": ("AC Wi-Fi Router", 60.0),
        "DSL-MODEM": ("DSL Modem", 40.0),
        "SFP-MOD": ("SFP Transceiver", 30.0),
    },
    asset_types=["fiber_ont", "wifi_router", "dsl_modem", "street_cabinet"],
    issues=[
        IssueType("network_outage", "fiber_no_signal",
                  ["no internet", "internet down", "no lights", "no signal", "fiber", "box", "no connection", "offline"],
                  "fiber_repair", 3, ["ONT-200", "FIBER-PATCH"], 75, "p2_high"),
        IssueType("network_outage", "intermittent",
                  ["keeps dropping", "intermittent", "slow", "drops out", "unstable", "buffering"],
                  "network_config", 2, ["ROUTER-AC"], 50, "p3_normal"),
        IssueType("new_install", "fiber_activation",
                  ["new connection", "install", "activate", "set up", "new line"],
                  "ont_install", 2, ["ONT-200", "ROUTER-AC", "FIBER-PATCH"], 90, "p3_normal"),
        IssueType("equipment_fault", "router_dead",
                  ["router", "wifi not working", "modem dead", "no wifi"],
                  "network_config", 2, ["ROUTER-AC"], 40, "p3_normal"),
        IssueType("outage_major", "cabinet_down",
                  ["whole street", "area outage", "neighbourhood", "multiple homes", "cabinet"],
                  "fiber_repair", 4, ["SFP-MOD", "SPLICE-KIT"], 120, "p1_critical"),
    ],
    sla=_DEFAULT_SLA,
)


HVAC = VerticalPack(
    key="hvac",
    label="HVAC Maintenance & Repair",
    skills={
        "hvac_diag": "HVAC Diagnostics",
        "refrigeration": "Refrigeration / Sealed System",
        "electrical_hvac": "HVAC Electrical",
        "ductwork": "Ductwork & Airflow",
        "controls": "Thermostats & Controls",
    },
    parts={
        "CAP-45": ("Run Capacitor 45uF", 22.0),
        "COMP-3T": ("Compressor 3-Ton", 480.0),
        "REFRIG-R410": ("R-410A Refrigerant (lb)", 12.0),
        "CONTACTOR": ("Contactor Relay", 18.0),
        "THERMOSTAT": ("Smart Thermostat", 130.0),
        "BLOWER-MOT": ("Blower Motor", 210.0),
    },
    asset_types=["hvac_rooftop", "split_ac", "heat_pump", "chiller"],
    issues=[
        IssueType("no_cooling", "compressor_fault",
                  ["not cooling", "no cold air", "ac not working", "warm air", "no cooling", "blowing hot"],
                  "refrigeration", 3, ["CAP-45", "REFRIG-R410"], 90, "p2_high"),
        IssueType("no_heating", "heat_fault",
                  ["no heat", "not heating", "cold", "furnace", "heater not working"],
                  "hvac_diag", 3, ["CONTACTOR"], 80, "p2_high"),
        IssueType("airflow", "weak_airflow",
                  ["weak airflow", "no air", "fan not", "blower", "low air"],
                  "ductwork", 2, ["BLOWER-MOT"], 70, "p3_normal"),
        IssueType("maintenance", "tune_up",
                  ["maintenance", "tune up", "service", "filter", "annual"],
                  "hvac_diag", 1, [], 45, "p4_low"),
        IssueType("critical_cooling", "server_room",
                  ["server room", "data center", "critical cooling", "overheating equipment"],
                  "refrigeration", 4, ["COMP-3T", "REFRIG-R410"], 150, "p1_critical"),
    ],
    sla=_DEFAULT_SLA,
)


UTILITIES = VerticalPack(
    key="utilities",
    label="Utilities (Power / Water / Gas)",
    skills={
        "power_line": "Power Line / Distribution",
        "metering": "Smart Metering",
        "water_main": "Water Main & Leaks",
        "gas_safe": "Gas (Certified)",
        "transformer": "Transformer & Substation",
    },
    parts={
        "METER-SMART": ("Smart Meter", 95.0),
        "FUSE-HV": ("HV Fuse", 35.0),
        "XFMR-25": ("25kVA Transformer", 1200.0),
        "PIPE-CLAMP": ("Water Pipe Clamp", 15.0),
        "GAS-VALVE": ("Gas Shutoff Valve", 70.0),
        "INSULATOR": ("Line Insulator", 28.0),
    },
    asset_types=["power_meter", "transformer", "water_main", "gas_line"],
    issues=[
        IssueType("power_outage", "line_down",
                  ["power out", "no electricity", "outage", "line down", "no power", "blackout"],
                  "power_line", 4, ["FUSE-HV", "INSULATOR"], 120, "p1_critical"),
        IssueType("gas_leak", "leak_suspected",
                  ["gas smell", "gas leak", "smell gas", "rotten egg"],
                  "gas_safe", 4, ["GAS-VALVE"], 90, "p1_critical", required_cert="gas_safe_cert"),
        IssueType("water_leak", "main_leak",
                  ["water leak", "burst pipe", "no water", "flooding", "low pressure"],
                  "water_main", 3, ["PIPE-CLAMP"], 100, "p2_high"),
        IssueType("metering", "meter_fault",
                  ["meter", "billing", "reading wrong", "smart meter"],
                  "metering", 2, ["METER-SMART"], 50, "p3_normal"),
        IssueType("transformer", "xfmr_fault",
                  ["transformer", "substation", "buzzing", "sparks"],
                  "transformer", 5, ["XFMR-25", "FUSE-HV"], 180, "p1_critical"),
    ],
    sla=_DEFAULT_SLA,
)


PACKS: dict[str, VerticalPack] = {p.key: p for p in (TELECOM, HVAC, UTILITIES)}


# Dynamic checklists per issue category (FR-9.4). Falls back to a generic safety checklist.
CHECKLISTS: dict[str, list[str]] = {
    "network_outage": ["Signal level verified", "ONT/router status LEDs", "Speed test ≥ plan", "Cabling inspected"],
    "new_install": ["Service activated", "Speed test ≥ plan", "Wi-Fi configured", "Customer walkthrough done"],
    "equipment_fault": ["Device replaced/repaired", "Connectivity verified", "Old unit collected"],
    "outage_major": ["Fault isolated", "Splice/term verified", "Area service restored", "Incident logged"],
    "no_cooling": ["Refrigerant pressures checked", "Capacitor/contactor tested", "Cooling delta-T verified", "Filter checked"],
    "no_heating": ["Ignition/heat verified", "Gas/element checked", "Airflow verified", "CO check"],
    "airflow": ["Blower operation", "Duct/filter inspected", "Airflow restored"],
    "maintenance": ["Filter replaced", "Coils cleaned", "System cycle tested", "Readings logged"],
    "critical_cooling": ["Redundancy confirmed", "Temperature stabilized", "Root cause logged"],
    "power_outage": ["Fault located", "Isolation verified", "Power restored", "Safety sign-off"],
    "gas_leak": ["Area evacuated/ventilated", "Leak located & isolated", "Gas reading 0 ppm", "Safety sign-off"],
    "water_leak": ["Supply isolated", "Leak repaired", "Pressure restored", "No-leak verified"],
    "metering": ["Meter installed/configured", "Reading verified", "Customer account synced"],
    "transformer": ["De-energized & locked out", "Component replaced", "Re-energized & tested"],
}
_GENERIC_CHECKLIST = ["Site safety check", "Work performed", "Operation verified", "Customer sign-off"]


def get_checklist(category: str) -> list[str]:
    return CHECKLISTS.get(category, _GENERIC_CHECKLIST)


def get_template(vertical: str, category: str, subtype: str | None = None) -> dict:
    """Work-order template per job type (FR-2.7): pre-filled skill/parts/checklist/duration."""
    pack = get_pack(vertical)
    issue = pack.find_issue(category, subtype)
    if not issue:
        return {"category": category, "checklist": _GENERIC_CHECKLIST}
    return {
        "category": issue.category, "subtype": issue.subtype,
        "required_skills": [{"code": issue.skill_code, "min_level": issue.min_level}],
        "predicted_parts": [{"sku": s, "qty": 1} for s in issue.parts],
        "est_duration_min": issue.base_duration_min,
        "required_cert": issue.required_cert,
        "checklist": get_checklist(issue.category),
    }


def get_pack(vertical: str) -> VerticalPack:
    return PACKS.get(vertical, TELECOM)
