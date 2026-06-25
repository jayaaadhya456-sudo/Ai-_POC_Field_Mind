"""Unit tests for NOC alarm/ticket correlation (docs/testing §5.1)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.services.correlation import cluster


def _ts(off: int) -> datetime:
    return datetime(2026, 6, 24, 10, 0, tzinfo=timezone.utc) + timedelta(minutes=off)


def test_6_colocated_alarms_form_one_major_cluster():
    alarms = [{"id": f"a{i}", "zone": "DE-MUC-01", "raised_at": _ts(i)} for i in range(6)]
    out = cluster(alarms, work_orders=[])
    assert len(out) == 1
    assert out[0]["alarm_count"] == 6
    assert out[0]["major"] is True


def test_two_zones_do_not_merge():
    alarms = [
        {"id": "a1", "zone": "DE-MUC-01", "raised_at": _ts(0)},
        {"id": "a2", "zone": "FR-PAR-04", "raised_at": _ts(0)},
    ]
    assert cluster(alarms, work_orders=[]) == []  # both singletons, filtered out


def test_p1_with_three_alarms_is_major():
    alarms = [{"id": f"a{i}", "zone": "Z1", "raised_at": _ts(i)} for i in range(3)]
    wos = [{"id": "w1", "zone": "Z1", "created_at": _ts(1), "priority": "P1"}]
    out = cluster(alarms, wos)
    assert len(out) == 1 and out[0]["major"] is True


def test_alarms_outside_window_split():
    alarms = [
        {"id": "a1", "zone": "Z1", "raised_at": _ts(0)},
        {"id": "a2", "zone": "Z1", "raised_at": _ts(0)},
        {"id": "a3", "zone": "Z1", "raised_at": _ts(30)},  # 30 min later, far outside ±5
    ]
    out = cluster(alarms, work_orders=[])
    assert len(out) == 1  # the two near alarms; the lone one is filtered
    assert out[0]["alarm_count"] == 2


def test_cluster_links_work_orders():
    alarms = [{"id": f"a{i}", "zone": "Z1", "raised_at": _ts(i)} for i in range(5)]
    wos = [{"id": "w1", "zone": "Z1", "created_at": _ts(1), "priority": "P2"}]
    out = cluster(alarms, wos)
    member_kinds = {m["kind"] for m in out[0]["members"]}
    assert member_kinds == {"alarm", "wo"}
