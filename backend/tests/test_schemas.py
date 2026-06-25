"""Unit tests for the Pydantic inter-agent contracts (docs/04 §7)."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.schemas import DispatchRecommendation, RescheduleOptions, Understanding, UnderstandingResponse


def _valid_understanding() -> dict:
    return {
        "issue_type": {"value": "FTTH LOS", "taxonomy_id": "CONN.OPT.LOS", "confidence": 0.94},
        "root_cause_candidates": [{"value": "Fibre break", "confidence": 0.55}],
        "priority": {"value": "P1", "confidence": 0.9, "drivers": ["full_outage"]},
        "sla_target": {"response_mins": 240, "restore_mins": 1440},
        "required_skills": [{"code": "FTTH_CERTIFIED", "confidence": 0.95}],
        "est_duration_min": {"value": 105, "range": [90, 120], "confidence": 0.79},
        "spare_parts": [{"code": "FPC-SC-2M", "confidence": 0.85}],
        "network_impact": {"estimated_customers_affected": 350, "revenue_risk": "high"},
        "repeat_failure_probability": 0.82,
        "dispatch_readiness": {"score": 0.86, "blockers": []},
        "flags": ["escalation_candidate"],
    }


def test_understanding_contract_validates():
    u = Understanding.model_validate(_valid_understanding())
    assert u.priority.value == "P1"


def test_priority_enum_is_enforced():
    bad = _valid_understanding()
    bad["priority"]["value"] = "P9"
    with pytest.raises(ValidationError):
        Understanding.model_validate(bad)


def test_confidence_bounds_enforced():
    bad = _valid_understanding()
    bad["issue_type"]["confidence"] = 1.5
    with pytest.raises(ValidationError):
        Understanding.model_validate(bad)


def test_understanding_response_routing_enum():
    resp = UnderstandingResponse(
        work_order_id="wo1", source_channel="web", language_detected="de-DE",
        understanding=Understanding.model_validate(_valid_understanding()),
        overall_confidence=0.86, routing_decision="dispatcher_review",
    )
    assert resp.routing_decision == "dispatcher_review"


def test_dispatch_recommendation_contract():
    rec = DispatchRecommendation(
        work_order_id="wo1", eligible_count=4, candidate_count=11,
        recommendations=[{
            "rank": 1, "technician_id": "t1", "technician_name": "Raj K.",
            "dispatch_score": 0.87, "eta_mins": 22, "expected_sla": "met",
            "sub_scores": {"travel_eta": 0.91, "sla_risk_margin": 0.88, "network_criticality": 1.0,
                           "workload_balance": 0.74, "performance_tech_ftf": 0.95, "skill_proficiency": 0.8},
            "reason": "Closest certified engineer.",
        }],
        confidence=0.92,
    )
    assert rec.recommendations[0].expected_sla == "met"


def test_reschedule_options_contract():
    ro = RescheduleOptions(
        run_id="r1", event_id="e1",
        options=[{"index": 0, "label": "Minimize SLA risk", "assignments_changed": 3,
                  "travel_saved_mins": 12, "sla_improvement": "+2 saved", "confidence": 0.88,
                  "reason": "Re-routes the emergency."}],
    )
    assert ro.options[0].label == "Minimize SLA risk"
