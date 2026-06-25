"""Unit tests for the agent orchestration (dispatch, reschedule, understanding)."""
from __future__ import annotations

from app.agents.dispatch import run_dispatch
from app.agents.reschedule import run_reschedule
from app.agents.understanding import run_understanding
from app.services.llm import _stub_extract
from app.services.maps import haversine_eta
from tests.factories import NOW, fixed_demo_techs, fixed_demo_wo, make_tech_dict, make_wo_dict


# --- Agent 2 ----------------------------------------------------------------
def test_dispatch_returns_ranked_with_subscores():
    res = run_dispatch(fixed_demo_wo(), fixed_demo_techs(), eta_fn=haversine_eta, now=NOW)
    assert res["candidate_count"] == 5
    assert res["eligible_count"] == 3  # two are ineligible (skill / zone)
    top = res["recommendations"][0]
    assert top["rank"] == 1
    assert top["reason"]
    assert set(top["sub_scores"]) >= {"travel_eta", "sla_risk_margin", "network_criticality"}


def test_dispatch_never_returns_ineligible_tech():
    res = run_dispatch(fixed_demo_wo(), fixed_demo_techs(), eta_fn=haversine_eta, now=NOW)
    ids = {r["technician_id"] for r in res["recommendations"]}
    assert "t-4" not in ids and "t-5" not in ids  # wrong skill / wrong zone


def test_dispatch_infeasible_is_safe():
    techs = [make_tech_dict("x", skills={"MPLS"})]  # nobody qualified
    res = run_dispatch(make_wo_dict(), techs, eta_fn=haversine_eta, now=NOW)
    assert res["recommendations"] == []
    assert res["infeasible_reason"]
    assert res["eligible_count"] == 0


def test_dispatch_is_deterministic():
    a = run_dispatch(fixed_demo_wo(), fixed_demo_techs(), eta_fn=haversine_eta, now=NOW)
    b = run_dispatch(fixed_demo_wo(), fixed_demo_techs(), eta_fn=haversine_eta, now=NOW)
    assert a["recommendations"][0]["technician_id"] == b["recommendations"][0]["technician_id"]
    assert a["recommendations"][0]["dispatch_score"] == b["recommendations"][0]["dispatch_score"]


# --- Agent 3 ----------------------------------------------------------------
def test_reschedule_produces_options():
    wos = [make_wo_dict("w1"), make_wo_dict("w2", lat=48.160, lng=11.610)]
    techs = fixed_demo_techs()[:3]
    res = run_reschedule(wos, techs, eta_fn=haversine_eta, now=NOW)
    assert 1 <= len(res["options"]) <= 3
    assert res["options"][0]["label"] == "Minimize SLA risk"
    for opt in res["options"]:
        assert opt["reason"]
        assert 0.0 <= opt["confidence"] <= 1.0


def test_reschedule_empty_slice_is_safe():
    assert run_reschedule([], [], eta_fn=haversine_eta, now=NOW) == {"options": []}


# --- Agent 1 ----------------------------------------------------------------
def _sla(tier, priority):
    return {"P1": (240, 1440), "P2": (480, 2160), "P3": (1440, 4320), "P4": (2880, 8640)}[priority]


def test_understanding_german_los_is_fiber_p1():
    ctx = {"customer_tier": "premium", "downstream_customers": 350, "is_backhaul": True, "repeat_fault": True}
    res = run_understanding(
        "wo1", "web", "Internet aus, rotes LOS-Licht am Glasfaser-Kästchen.",
        ctx, _stub_extract, _sla,
    )
    u = res["understanding"]
    assert u["issue_type"]["taxonomy_id"] == "CONN.OPT.LOS"
    assert u["priority"]["value"] == "P1"
    codes = {s["code"] for s in u["required_skills"]}
    assert {"FTTH_CERTIFIED", "OTDR"} <= codes
    assert res["language_detected"] == "de-DE"
    assert res["routing_decision"] in ("auto_proceed", "dispatcher_review")


def test_understanding_sla_comes_from_lookup_not_llm():
    called = {}

    def sla(tier, priority):
        called["hit"] = (tier, priority)
        return (111, 2222)

    ctx = {"customer_tier": "banking", "downstream_customers": 10, "is_backhaul": False, "repeat_fault": False}
    res = run_understanding("wo1", "web", "Fibre down, red LOS light.", ctx, _stub_extract, sla)
    assert res["understanding"]["sla_target"] == {"response_mins": 111, "restore_mins": 2222}
    assert called["hit"][0] == "banking"


def test_understanding_invalid_extract_routes_to_triage():
    def bad_extract(raw, ctx):
        return {"issue_type": {"value": "x"}, "priority": {"value": "NOT_A_PRIORITY"}}

    ctx = {"customer_tier": "standard", "downstream_customers": 1, "repeat_fault": False}
    res = run_understanding("wo1", "web", "junk", ctx, bad_extract, _sla)
    assert res["routing_decision"] == "human_triage"
