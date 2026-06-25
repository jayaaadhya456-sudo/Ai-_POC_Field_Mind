"""The determinism guard that protects the demo (docs/testing §7).

With a fixed seed + fixed inputs, the same work order picks the same technician
with the same score every run. If this breaks, the demo is no longer reproducible
— treat it like a build break.
"""
from __future__ import annotations

import os

os.environ.setdefault("OPTIMIZER_SEED", "42")

from app.agents.dispatch import run_dispatch  # noqa: E402
from app.services.maps import haversine_eta  # noqa: E402
from tests.factories import NOW, fixed_demo_techs, fixed_demo_wo  # noqa: E402


def test_demo_dispatch_is_deterministic():
    a = run_dispatch(fixed_demo_wo(), fixed_demo_techs(), eta_fn=haversine_eta, now=NOW)
    b = run_dispatch(fixed_demo_wo(), fixed_demo_techs(), eta_fn=haversine_eta, now=NOW)
    assert a["recommendations"][0]["technician_id"] == b["recommendations"][0]["technician_id"]
    assert a["recommendations"][0]["dispatch_score"] == b["recommendations"][0]["dispatch_score"]
