"""Domain Pack abstraction — all domain-specific knowledge in one swappable object.

FieldMind's engine (optimizer, state machine, agents, workers, API) is domain-neutral.
Everything that makes the demo "telecom" vs "renewable" vs "facilities" lives in a
`DomainPack`: the synthetic world (skills/parts/zones/SLA/criticality), the keyword
understanding rules, the impact model, and the UI branding. `app.domains.get_domain()`
returns the pack selected by `settings.domain` — change one env var to re-skin the
whole product for a different client.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field


@dataclass(frozen=True)
class ExtractRule:
    """One keyword -> canned-understanding mapping used by the stub extractor.

    The stub extractor picks the first rule whose keywords appear in the raw text;
    deterministic rules then own SLA/readiness/confidence downstream (the LLM, when
    enabled, only reads language). `priority.value` is always one of P1..P4 — a
    domain-neutral 4-level severity (P1 = "Critical") so SLA lookup, scoring and the
    UI priority pill stay unchanged across domains.
    """
    keywords: tuple[str, ...]
    issue: dict                       # {"value","taxonomy_id","confidence"}
    causes: list[dict]                # [{"value","confidence"}]
    skills: list[dict]                # [{"code","confidence"}]
    parts: list[dict]                 # [{"code","confidence"}]
    priority: dict                    # {"value":"P1..P4","confidence","drivers":[...]}
    duration: dict                    # {"value","range":[min,max],"confidence"}
    revenue_rule: str = "fixed:low"   # how impact_fn derives the revenue/severity hint


@dataclass(frozen=True)
class DomainPack:
    """A complete industry vocabulary + ruleset + branding for FieldMind."""
    key: str
    brand: dict                       # name, tagline, zone_label, impact_title, kpi_label, ...

    # --- synthetic world (consumed by scripts/seed.py) ---------------------
    skills: list[tuple[str, str, str]]          # (code, name, category)
    parts: list[tuple[str, str, str]]           # (code, name, category)
    customer_names: list[str]                   # realistic account/site names for this industry
    tiers: list[str]
    tier_weights: list[int]                     # sampling weights, len == len(tiers)
    criticality: dict[str, float]               # tier -> [0,1] criticality weight
    sla_matrix: dict[str, tuple[int, int]]      # P1..P4 -> (response_mins, restore_mins)
    zones: list[tuple[str, float, float]]       # (code, lat, lng)
    category_skills: dict[str, list[str]]       # category -> skill codes
    category_parts: dict[str, list[str]]        # category -> part codes
    generic_van_part: str                       # a part every tech carries
    asset_types: list[list[dict]]               # equipment choices per site
    raw_templates: dict[str, list[str]]         # category -> sample work-order texts
    wo_categories: list[tuple[str, int]]        # (category, weight) for WO generation
    channels: list[tuple[str, int]]             # (source_channel, weight)
    tech_categories: list[tuple[str, int]]      # (primary category, weight) for techs
    critical_node_prob: float                   # P(site is a critical/backhaul node)
    magnitude_fn: Callable[[str, bool], int]    # (tier, critical_node) -> impact magnitude
    address_fn: Callable[[], str]               # a locale-appropriate street address

    # --- understanding (consumed by services/llm.py) ----------------------
    extract_rules: list[ExtractRule]
    fallback_rule: ExtractRule
    # (extracted, ctx) -> {"impact": {...}, "network_impact": {...}}
    impact_fn: Callable[[dict, dict], dict]

    # --- demo scenarios (consumed by scripts/seed.py + main.py injectors) --
    flagship: dict                              # {"zone","raw_text"} hero WO
    emergency: dict                             # {"raw_text","sla_target","tier"}
    outage_cluster: dict                        # {"zone","primary_alarm","secondary_alarm","raw_texts"}

    lang_default: str = "en-GB"

    def skill_to_category(self) -> dict[str, str]:
        out: dict[str, str] = {}
        for cat, codes in self.category_skills.items():
            for c in codes:
                out[c] = cat
        return out
