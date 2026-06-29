"""End-to-end smoke test of the demo loop (10-POC §10 Definition of Done).

Run:  ./.venv/Scripts/python.exe -m tests.smoke_test
Exercises: reset -> customer request (triage+dispatch) -> queue/recommendation ->
override -> tech status flow + AI report -> disruption (emergency) -> before/after ROI.
"""
from __future__ import annotations

import sys

from fastapi.testclient import TestClient

from app.main import app

client: TestClient = None  # set in main() within the lifespan context
PASS, FAIL = "PASS", "FAIL"
failures = 0


def check(name: str, cond: bool, extra: str = "") -> None:
    global failures
    print(f"  [{PASS if cond else FAIL}] {name}{(' — ' + extra) if extra else ''}")
    if not cond:
        failures += 1


def main() -> int:
    global client
    with TestClient(app) as c:  # context manager runs the lifespan (init_db + auto-seed)
        client = c
        return _run()


def _run() -> int:
    print("1. Reset demo to clean state")
    r = client.post("/api/v1/demo/reset", params={"vertical": "telecom"})
    check("reset 200", r.status_code == 200, str(r.status_code))
    check("seeded technicians", r.json()["reset"]["technicians"] == 80)

    print("2. Customer submits a free-text fiber complaint")
    r = client.post("/api/v1/requests", json={
        "raw_text": "My internet has been down since this morning, no lights on the box."})
    check("request 201", r.status_code == 201, str(r.status_code))
    body = r.json()
    triage = body["ai_triage"]
    check("classified network_outage", triage["issue_category"] == "network_outage",
          triage["issue_category"])
    check("predicted fiber skill", any(s["code"] == "fiber_repair" for s in triage["required_skills"]))
    check("confidence present", 0 < triage["confidence"] <= 1, str(triage["confidence"]))
    wo_id = body["work_order_id"]
    decision = body["dispatch"]
    check("dispatch produced a recommendation", decision.get("recommended") is not None,
          decision.get("decision", ""))

    print("3. Dispatcher queue + explainability drawer")
    r = client.get("/api/v1/dispatch/queue")
    check("queue 200", r.status_code == 200)
    items = r.json()["items"]
    check("queue has recommendations", all(i["recommendation"] for i in items) if items else True,
          f"{len(items)} items")
    rec = client.get(f"/api/v1/work-orders/{wo_id}/recommendation").json()
    check("explanation text grounded", "min" in rec["recommended"]["explanation"].lower()
          or "away" in rec["recommended"]["explanation"].lower())
    check("alternatives ranked", isinstance(rec["alternatives"], list))

    print("4. Override (human-in-the-loop + learning signal)")
    alts = rec["alternatives"]
    if alts:
        ov = client.post(f"/api/v1/work-orders/{wo_id}/override",
                         json={"technician_id": alts[0]["technician_id"],
                               "reason": "customer continuity request"})
        check("override 200", ov.status_code == 200, str(ov.status_code))
        check("learning signal logged", ov.json().get("learning_signal_logged") is True)

    print("5. Technician flow: status transitions + AI-drafted report")
    # find an assigned WO and its tech
    q = client.get("/api/v1/dispatch/sla-risks").json()
    techs = client.get("/api/v1/technicians").json()["items"]
    # use the overridden assignment if available
    assigned_tech = alts[0]["technician_id"] if alts else techs[0]["technician_id"]
    jobs = client.get("/api/v1/technicians/me/jobs",
                      params={"technician_id": assigned_tech}).json()["jobs"]
    if jobs:
        jid = jobs[0]["work_order_id"]
        for st in ["accepted", "en_route", "on_site", "in_progress", "completed"]:
            sr = client.post(f"/api/v1/work-orders/{jid}/status", json={"status": st})
            check(f"transition -> {st}", sr.status_code == 200, str(sr.status_code))
        rep = client.post(f"/api/v1/work-orders/{jid}/report",
                          json={"ai_assist": True, "notes": "Replaced ONT, verified 1Gbps sync.",
                                "parts_used": [{"sku": "ONT-200", "qty": 1}],
                                "checklist": [{"item": "Signal verified", "result": "pass"}],
                                "signature_data_url": "data:image/png;base64,xx"})
        check("AI-drafted report", rep.json().get("ai_drafted") is True)

    print("6. Disruption: emergency (P1) auto-dispatch")
    em = client.post("/api/v1/demo/disruption",
                     json={"type": "emergency", "raw_text": "Whole street outage, multiple homes down"})
    check("emergency 200", em.status_code == 200, str(em.status_code))
    check("emergency is P1", em.json().get("triage", {}).get("priority") == "p1_critical",
          em.json().get("triage", {}).get("priority", "?"))

    print("7. Traffic disruption + re-optimization")
    tr = client.post("/api/v1/demo/disruption", json={"type": "traffic_incident", "region": "south"})
    check("traffic reoptimized", tr.status_code == 200 and "reoptimized" in tr.json())

    print("8. ROI: before/after baseline")
    ba = client.get("/api/v1/analytics/before-after").json()
    check("before/after computed", "deltas" in ba, ba.get("note", ""))
    if "deltas" in ba:
        d = ba["deltas"]
        print(f"     travel {d['avg_travel_min']['before']}->{d['avg_travel_min']['after']} min, "
              f"FTFR {ba['before']['ftfr_proxy']}->{ba['after']['ftfr_proxy']}, "
              f"SLA {ba['before']['sla_compliance']}->{ba['after']['sla_compliance']}")
        check("AI improves first-time-fix", ba["after"]["ftfr_proxy"] >= ba["before"]["ftfr_proxy"])

    print(f"\n{'ALL PASSED' if failures == 0 else str(failures) + ' CHECK(S) FAILED'}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
