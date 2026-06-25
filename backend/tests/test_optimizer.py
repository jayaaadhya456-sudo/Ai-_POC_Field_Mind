"""Unit tests for the deterministic decision core (constraints + scoring + solve)."""
from __future__ import annotations

from datetime import timedelta

from app.optimizer.constraints import (
    feasibility_reasons,
    filter_feasible,
    infeasible_reason,
    is_feasible,
)
from app.optimizer.scoring import DEFAULT_WEIGHTS, score, sla_level, subscores
from app.optimizer.solve import margin_confidence, rank_candidates
from tests.factories import NOW, make_tech_dict, make_wo_dict


# --- feasibility ------------------------------------------------------------
def test_certified_in_zone_tech_is_feasible():
    assert is_feasible(make_tech_dict("t1"), make_wo_dict(), NOW)


def test_missing_skill_is_eliminated():
    tech = make_tech_dict("t1", skills={"MPLS"})
    assert not is_feasible(tech, make_wo_dict(), NOW)
    assert feasibility_reasons(tech, make_wo_dict(), NOW)["has_skills"] is False


def test_wrong_zone_is_eliminated():
    tech = make_tech_dict("t1", zone="FR-PAR-04")
    assert not is_feasible(tech, make_wo_dict(), NOW)


def test_inactive_is_eliminated():
    tech = make_tech_dict("t1", active=False)
    assert not is_feasible(tech, make_wo_dict(), NOW)


def test_missing_primary_part_is_eliminated():
    tech = make_tech_dict("t1", parts={"SFP-10G-LR"})
    assert not is_feasible(tech, make_wo_dict(spare_parts=["FPC-SC-2M"]), NOW)


def test_filter_returns_only_eligible():
    techs = [
        make_tech_dict("ok"),
        make_tech_dict("nope-skill", skills={"MPLS"}),
        make_tech_dict("nope-zone", zone="FR-LYO-05"),
    ]
    elig = filter_feasible(techs, make_wo_dict(), NOW)
    assert [t["id"] for t in elig] == ["ok"]


def test_infeasible_reason_points_at_skills():
    techs = [make_tech_dict("a", skills={"MPLS"}), make_tech_dict("b", skills={"BGP"})]
    msg = infeasible_reason(techs, make_wo_dict(), NOW)
    assert "skill" in msg.lower()


# --- scoring ----------------------------------------------------------------
def test_subscores_in_unit_range():
    s = subscores(make_tech_dict("t1"), make_wo_dict(), eta_mins=20, now=NOW)
    assert set(s) == set(DEFAULT_WEIGHTS)
    assert all(0.0 <= v <= 1.0 for v in s.values())


def test_closer_tech_scores_higher_on_travel():
    near = subscores(make_tech_dict("t1"), make_wo_dict(), eta_mins=10, now=NOW)
    far = subscores(make_tech_dict("t2"), make_wo_dict(), eta_mins=90, now=NOW)
    assert near["travel_eta"] > far["travel_eta"]


def test_criticality_reflects_tier():
    bank = subscores(make_tech_dict("t1"), make_wo_dict(tier="banking"), 20, NOW)
    res = subscores(make_tech_dict("t1"), make_wo_dict(tier="standard"), 20, NOW)
    assert bank["network_criticality"] > res["network_criticality"]


def test_tech_ftf_used_for_job_category():
    s = subscores(make_tech_dict("t1", tech_ftf={"fiber": 0.97}), make_wo_dict(), 20, NOW)
    assert s["performance_tech_ftf"] == 0.97


def test_sla_level_breach_when_no_slack():
    wo = make_wo_dict(restore_mins=10, est_duration_min=120)
    assert sla_level(make_tech_dict("t1"), wo, eta_mins=60, now=NOW) == "breach"


def test_score_is_weighted_sum():
    combined, subs = score(make_tech_dict("t1"), make_wo_dict(), DEFAULT_WEIGHTS, 20, NOW)
    manual = round(sum(DEFAULT_WEIGHTS[k] * subs[k] for k in DEFAULT_WEIGHTS), 4)
    assert combined == manual


# --- ranking / determinism --------------------------------------------------
def test_ranking_orders_by_score_then_id():
    techs = [
        make_tech_dict("t-b", lat=48.150, lng=11.600),  # farther
        make_tech_dict("t-a", lat=48.139, lng=11.576),  # closer
    ]
    eta = {"t-a": 8.0, "t-b": 40.0}
    ranked = rank_candidates(techs, make_wo_dict(), DEFAULT_WEIGHTS, eta, NOW)
    assert ranked[0]["technician_id"] == "t-a"
    assert ranked[0]["rank"] == 1


def test_ranking_is_deterministic():
    techs = [make_tech_dict(f"t{i}", lat=48.137 + i * 0.001) for i in range(5)]
    eta = {t["id"]: 15.0 + i for i, t in enumerate(techs)}
    a = rank_candidates(techs, make_wo_dict(), DEFAULT_WEIGHTS, eta, NOW)
    b = rank_candidates(techs, make_wo_dict(), DEFAULT_WEIGHTS, eta, NOW)
    assert [r["technician_id"] for r in a] == [r["technician_id"] for r in b]


def test_margin_confidence_high_with_clear_leader():
    ranked = [{"dispatch_score": 0.9}, {"dispatch_score": 0.5}]
    assert margin_confidence(ranked, data_completeness=1.0) > 0.6


def test_margin_confidence_empty_is_zero():
    assert margin_confidence([]) == 0.0
