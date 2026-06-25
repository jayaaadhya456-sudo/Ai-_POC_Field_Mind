"""Bug-prevention guard tests (docs/implementation_guide §3, docs/testing §3).

One tripwire per known regression class that can be checked without external
infra. The DB/Redis-dependent guards (#5 concurrent confirm, #7 idempotency,
#12 alembic) live in tests/integration and run only when Postgres is available.
"""
from __future__ import annotations

import inspect

import pytest

from app.agents.dispatch import run_dispatch
from app.config import Settings
from app.optimizer import scoring
from app.services import llm
from app.services.assignments import IllegalTransition, transition
from app.services.maps import haversine_eta
from tests.factories import NOW, fixed_demo_techs, fixed_demo_wo, make_tech_dict, make_wo_dict


# #2 — LLM JSON: never prefill the assistant message (Sonnet 4.6 -> 400)
def test_no_prefill_in_llm_source():
    src = inspect.getsource(llm)
    # The bug is forcing JSON by prefilling the assistant message; guard the kwarg.
    assert "prefill=" not in src
    assert 'role": "assistant"' not in src and "role':'assistant'" not in src
    # tool_choice forced is the correct structured-output path
    assert "tool_choice" in src


# #3 — infeasibility safety: empty candidates never crashes / never indexes [0]
def test_empty_candidates_is_safe():
    res = run_dispatch(make_wo_dict(), [make_tech_dict("x", skills={"MPLS"})], eta_fn=haversine_eta, now=NOW)
    assert res["recommendations"] == []
    assert res["infeasible_reason"]


# #4 — determinism: same inputs -> identical assignment
def test_repeat_run_identical():
    a = run_dispatch(fixed_demo_wo(), fixed_demo_techs(), eta_fn=haversine_eta, now=NOW)
    b = run_dispatch(fixed_demo_wo(), fixed_demo_techs(), eta_fn=haversine_eta, now=NOW)
    assert a == b


# #6 — maps quota/latency: haversine fallback returns a plausible ETA
def test_maps_haversine_fallback():
    eta = haversine_eta(48.137, 11.575, 48.150, 11.600)
    assert 0 < eta < 120


# #8 — state machine: illegal transition raises
def test_illegal_transition_guard():
    with pytest.raises(IllegalTransition):
        transition("proposed", "completed")


# #9 — confidence never null: a forced-triage path still carries a low number
def test_confidence_default_low_not_null():
    from app.agents.understanding import _triage_response

    res = _triage_response("wo1", "web", "en-GB", "validation_failed")
    assert res["overall_confidence"] == 0.2
    assert res["routing_decision"] == "human_triage"


# #10 — weights validation: a profile that doesn't sum to 1.0 refuses to load
def test_weights_must_sum_to_one():
    with pytest.raises(ValueError):
        scoring._validate({"broken": {"travel_eta": 0.5, "sla_risk_margin": 0.2}})


# #11 — secrets never logged: safe_dict masks the api key
def test_secrets_masked_in_safe_dict():
    s = Settings(llm_mode="stub", anthropic_api_key="sk-ant-supersecret", jwt_secret="topsecret")
    safe = s.safe_dict()
    assert safe["anthropic_api_key"] == "***"
    assert safe["jwt_secret"] == "***"
    assert "supersecret" not in str(safe)
