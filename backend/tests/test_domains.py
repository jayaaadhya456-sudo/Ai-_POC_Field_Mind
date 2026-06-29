"""Domain-pack registry + the generic stub rule-runner / impact model."""
from __future__ import annotations

from app.domains import available_domains, facilities, get_domain, renewable, telecom
from app.services.llm import _match_rule, _stub_extract


def test_registry_has_packs_and_safe_fallback():
    assert {"telecom", "renewable", "facilities"} <= set(available_domains())
    assert get_domain("telecom").key == "telecom"
    assert get_domain("renewable").key == "renewable"
    assert get_domain("facilities").key == "facilities"
    assert get_domain("does-not-exist").key == "telecom"  # safe fallback


def test_facilities_rules_and_impact():
    d = facilities.PACK
    hvac = _match_rule("AC not cooling in Ward 3, temperature rising.", d)
    assert hvac.issue["taxonomy_id"] == "HVAC.COOL.FAIL"
    assert hvac.priority["value"] == "P1"
    assert "HVAC_CERTIFIED" in {s["code"] for s in hvac.skills}
    # life-safety + lift keywords beat the generic HVAC rule
    assert _match_rule("Fire alarm panel activation, smoke detected.", d).issue["taxonomy_id"] == "FIRE.LS.ALARM"
    assert _match_rule("Lift stuck between floors, passengers trapped.", d).issue["taxonomy_id"] == "LIFT.STOP"
    # every rule's primary skill/part belongs to a matching technician category
    for rule in [*d.extract_rules, d.fallback_rule]:
        for s in rule.skills:
            assert s["code"] in d.skill_to_category()
    imp = d.impact_fn({"priority": {"value": "P1"}, "issue_type": {"value": "Fire & Life-Safety Alarm"}},
                      {"downstream_customers": 1200, "is_backhaul": True, "customer_tier": "hospital"})
    assert "occupants" in imp["impact"]["headline"]
    assert any(f["label"] == "Life safety" and f["value"] == "yes" for f in imp["impact"]["factors"])


def test_renewable_rule_matching_picks_right_asset():
    d = renewable.PACK
    inv = _match_rule("Inverter INV-102 high temperature shutdown at 102C, fan fault.", d)
    assert inv.issue["taxonomy_id"] == "INV.TEMP.TRIP"
    assert inv.priority["value"] == "P1"
    assert "INVERTER_CERT" in {s["code"] for s in inv.skills}

    # battery / transformer keywords win over the generic temperature rule
    assert _match_rule("BESS cell over temperature, cooling failure.", d).issue["taxonomy_id"] == "BESS.THERMAL"
    assert _match_rule("Transformer differential protection trip, oil high.", d).issue["taxonomy_id"] == "TX.PROT.TRIP"


def test_renewable_impact_is_generation_kw():
    d = renewable.PACK
    extracted = {"priority": {"value": "P1"}, "issue_type": {"value": "Inverter – High-Temperature Shutdown"}}
    imp = d.impact_fn(extracted, {"downstream_customers": 1800, "is_backhaul": True})
    assert "kW" in imp["impact"]["headline"]
    assert imp["impact"]["severity"] == "high"
    assert imp["network_impact"]["revenue_risk"] == "high"


def test_telecom_pack_preserves_original_network_impact():
    d = telecom.PACK
    assert _match_rule("Internet aus, rotes LOS-Licht.", d).issue["taxonomy_id"] == "CONN.OPT.LOS"
    extracted = {"priority": {"value": "P1"}, "issue_type": {"value": "x"}, "_revenue_rule": "downstream100_or_backhaul"}
    ni = d.impact_fn(extracted, {"downstream_customers": 350, "is_backhaul": True})["network_impact"]
    assert ni["estimated_customers_affected"] == 350
    assert ni["enterprise_customers"] == 14  # 350 // 25
    assert ni["revenue_risk"] == "high"


def test_stub_extract_default_domain_is_telecom_with_generic_impact():
    out = _stub_extract("Fibre down, red LOS light.", {"downstream_customers": 10, "is_backhaul": False})
    assert out["issue_type"]["taxonomy_id"] == "CONN.OPT.LOS"  # default DOMAIN=telecom
    assert out["impact"]["factors"]  # generic impact block is always emitted
    assert "_revenue_rule" not in out  # private key is stripped before returning
