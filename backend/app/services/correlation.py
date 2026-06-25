"""NOC alarm / ticket correlation (docs/workers_build §3, docs/05 §6).

Pure function over recent rows -> grouped clusters. Items belong to the same
incident when they share a zone and fall within a ±5-minute window (topology
proxy = same zone for the POC). A cluster is a *major incident* at >=5 alarms,
or >=3 alarms with a linked P1.
"""
from __future__ import annotations

import uuid
from datetime import timedelta

WINDOW = timedelta(minutes=5)
MAJOR_ALARM_COUNT = 5
MAJOR_WITH_P1 = 3


def cluster(alarms: list[dict], work_orders: list[dict]) -> list[dict]:
    """Return [{parent_id, members: [{kind, id}], major, alarm_count}, ...].

    Singletons (groups of one) are filtered out — a lone alarm is not an incident.
    """
    items = (
        [
            {"kind": "alarm", "id": a["id"], "zone": a["zone"], "ts": a["raised_at"], "priority": None}
            for a in alarms
        ]
        + [
            {
                "kind": "wo",
                "id": w["id"],
                "zone": w["zone"],
                "ts": w["created_at"],
                "priority": w.get("priority"),
            }
            for w in work_orders
        ]
    )
    items.sort(key=lambda x: (x["zone"], x["ts"]))

    clusters: list[list[dict]] = []
    for item in items:
        attached = False
        for c in clusters:
            if c[0]["zone"] == item["zone"] and abs(c[0]["ts"] - item["ts"]) <= WINDOW:
                c.append(item)
                attached = True
                break
        if not attached:
            clusters.append([item])

    return [_finalise(c) for c in clusters if len(c) > 1]


def _finalise(c: list[dict]) -> dict:
    n_alarms = sum(1 for x in c if x["kind"] == "alarm")
    has_p1 = any(x.get("priority") == "P1" for x in c)
    major = n_alarms >= MAJOR_ALARM_COUNT or (n_alarms >= MAJOR_WITH_P1 and has_p1)
    return {
        "parent_id": str(uuid.uuid4()),
        "members": [{"kind": x["kind"], "id": x["id"]} for x in c],
        "major": major,
        "alarm_count": n_alarms,
        "zone": c[0]["zone"],
    }
