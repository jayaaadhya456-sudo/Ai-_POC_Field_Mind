"""Agent 1 — Work Order Understanding (docs/05 §2, §4).

Topology: enrich -> detect_language -> rag_retrieve -> llm_extract -> validate ->
reconcile_rules -> network_impact -> dispatch_readiness -> score_confidence -> route.

The LLM extracts language fields; deterministic rules then own the
compliance-critical values (SLA from the policy table, never the model) and the
dispatch-readiness gate. Invalid extraction -> human_triage (rule #2: never feed
an unvalidated dict downstream).
"""
from __future__ import annotations

from collections.abc import Callable

from pydantic import ValidationError

from app.schemas import Understanding, UnderstandingResponse
from app.services.llm import detect_language

# Routing thresholds (docs/05 §4) — start high, lower as accuracy proves out.
AUTO_THRESHOLD = 0.90
REVIEW_THRESHOLD = 0.70


def _route(overall: float) -> str:
    if overall >= AUTO_THRESHOLD:
        return "auto_proceed"
    if overall >= REVIEW_THRESHOLD:
        return "dispatcher_review"
    return "human_triage"


def _overall_confidence(u: dict) -> float:
    """min of the compliance-critical fields (issue type, priority, skills)."""
    vals = [
        float(u["issue_type"].get("confidence", 0.0)),
        float(u["priority"].get("confidence", 0.0)),
    ]
    skills = u.get("required_skills") or []
    if skills:
        vals.append(sum(float(s.get("confidence", 0.0)) for s in skills) / len(skills))
    return round(min(vals), 3) if vals else 0.0


def _dispatch_readiness(ctx: dict, overall: float) -> dict:
    score = 0.95
    blockers: list[str] = []
    if not ctx.get("has_certified_tech_in_zone", True):
        score -= 0.35
        blockers.append("no_certified_tech_in_zone")
    if not ctx.get("has_part_in_zone", True):
        score -= 0.15
        blockers.append("primary_part_unavailable")
    if not ctx.get("has_location", True):
        score -= 0.25
        blockers.append("missing_location")
    if overall < REVIEW_THRESHOLD:
        score -= 0.20
        blockers.append("low_confidence")
    return {"score": round(max(0.0, score), 3), "blockers": blockers}


def _safe_taxonomy(issue: dict) -> dict:
    issue.setdefault("taxonomy_id", "GEN.SVC.UNKNOWN")
    issue.setdefault("value", "Unclassified")
    issue.setdefault("confidence", 0.5)
    return issue


def run_understanding(
    work_order_id: str,
    source_channel: str,
    raw_text: str,
    ctx: dict,
    extract_fn: Callable[[str, dict], dict],
    sla_lookup: Callable[[str, str], tuple[int, int]],
) -> dict:
    """Return an UnderstandingResponse-shaped dict (contract 7.1)."""
    language = detect_language(raw_text)

    # --- llm_extract (extract_fn already retries once internally) ----------
    try:
        extracted = extract_fn(raw_text, ctx)
    except Exception:
        return _triage_response(work_order_id, source_channel, language, "extraction_failed")

    extracted["issue_type"] = _safe_taxonomy(dict(extracted.get("issue_type", {})))

    # --- reconcile_rules: SLA from the policy table, not the model ---------
    tier = ctx.get("customer_tier", "standard")
    priority_val = extracted.get("priority", {}).get("value", "P3")
    # Clamp for the lookup only — an out-of-range priority must not crash the
    # reconcile step; Pydantic validation below routes the bad value to triage.
    lookup_priority = priority_val if priority_val in ("P1", "P2", "P3", "P4") else "P3"
    response_mins, restore_mins = sla_lookup(tier, lookup_priority)
    extracted["sla_target"] = {"response_mins": response_mins, "restore_mins": restore_mins}

    # repeat-fault flag derived from history (ctx), not the model
    if ctx.get("repeat_fault") and "repeat_issue_2x_30d" not in extracted.get("flags", []):
        extracted.setdefault("flags", []).append("repeat_issue_2x_30d")

    overall = _overall_confidence(extracted)
    extracted["dispatch_readiness"] = _dispatch_readiness(ctx, overall)

    # --- validate (rule #2: invalid -> triage) -----------------------------
    try:
        understanding = Understanding.model_validate(extracted)
    except ValidationError:
        return _triage_response(work_order_id, source_channel, language, "validation_failed")

    routing = _route(overall)
    # A blocker forces at least dispatcher review.
    if understanding.dispatch_readiness.blockers and routing == "auto_proceed":
        routing = "dispatcher_review"

    return UnderstandingResponse(
        work_order_id=work_order_id,
        source_channel=source_channel,
        language_detected=language,
        understanding=understanding,
        overall_confidence=overall,
        routing_decision=routing,
    ).model_dump()


def _triage_response(work_order_id: str, source_channel: str, language: str, reason: str) -> dict:
    """A contract-valid, low-confidence object that routes to human triage."""
    understanding = Understanding.model_validate(
        {
            "issue_type": {"value": "Needs human triage", "taxonomy_id": "GEN.SVC.UNKNOWN", "confidence": 0.2},
            "root_cause_candidates": [{"value": "Insufficient / unparseable input", "confidence": 1.0}],
            "priority": {"value": "P3", "confidence": 0.2, "drivers": [reason]},
            "sla_target": {"response_mins": 480, "restore_mins": 2880},
            "required_skills": [],
            "est_duration_min": {"value": 90, "range": [60, 120], "confidence": 0.2},
            "spare_parts": [],
            "network_impact": {},
            "impact": {"headline": "Needs human triage", "severity": "low", "factors": []},
            "repeat_failure_probability": 0.0,
            "dispatch_readiness": {"score": 0.0, "blockers": [reason]},
            "flags": ["needs_human_triage"],
        }
    )
    return UnderstandingResponse(
        work_order_id=work_order_id,
        source_channel=source_channel,
        language_detected=language,
        understanding=understanding,
        overall_confidence=0.2,
        routing_decision="human_triage",
    ).model_dump()
