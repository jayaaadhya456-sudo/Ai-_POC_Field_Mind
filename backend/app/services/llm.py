"""LLM wrapper (docs/05 §1). Claude handles language; nothing here scores.

Three modes:
  * stub      — deterministic, keyword-driven canned extraction. No API key,
                works offline, makes the demo reproducible. The default.
  * anthropic — live Claude via tool use / structured output. NEVER prefills the
                assistant message (Sonnet 4.6 returns 400 — bug-prevention rule #2).
  * ollama    — local offline model returning JSON.

`build_extract_fn` returns `(raw_text, ctx) -> dict` (the LLM portion of the
Understanding — the agent reconciles SLA / readiness by rule afterwards).
`build_explain_fn` returns `(facts: dict) -> str` — narrates real computed scores.
"""
from __future__ import annotations

import json
from collections.abc import Callable

import structlog

log = structlog.get_logger()

# Tool schema used in anthropic mode (docs/05 §1.1).
EXTRACT_TOOL = {
    "name": "emit_understanding",
    "description": "Return the structured understanding of the telecom work order.",
    "input_schema": {
        "type": "object",
        "properties": {
            "issue_type": {"type": "object"},
            "root_cause_candidates": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {"value": {"type": "string"}, "confidence": {"type": "number"}},
                },
            },
            "priority": {
                "type": "object",
                "properties": {
                    "value": {"type": "string", "enum": ["P1", "P2", "P3", "P4"]},
                    "confidence": {"type": "number"},
                    "drivers": {"type": "array", "items": {"type": "string"}},
                },
            },
            "required_skills": {"type": "array"},
            "est_duration_min": {"type": "object"},
            "spare_parts": {"type": "array"},
            "network_impact": {"type": "object"},
            "repeat_failure_probability": {"type": "number"},
            "flags": {"type": "array"},
        },
        "required": ["issue_type", "priority", "required_skills", "est_duration_min"],
    },
}

SYSTEM_PROMPT = (
    "You are a telecom field-service work-order analyst. Given a customer's raw "
    "request (any language) plus retrieved context (similar resolved tickets, "
    "equipment on account, the skills taxonomy, the parts catalog, "
    "downstream-customer counts), call emit_understanding.\n"
    "Rules:\n"
    "- Map issue_type and required_skills ONLY to codes present in the provided context.\n"
    "- root_cause_candidates: rank 2-4 plausible causes with confidences summing ~1.0.\n"
    "- priority reflects impact + repeat-fault + dependency; do NOT inflate on the word 'urgent'.\n"
    "- network_impact: estimate customers/enterprise affected and backhaul risk from the "
    "site's downstream-customer count and equipment role.\n"
    "- Every field carries confidence in [0,1]; lower it when the text is thin/ambiguous.\n"
    "- Respond only via the tool. No commentary."
)

EXPLAIN_SYSTEM = (
    "Explain the dispatch decision in 1-2 sentences from the given scores. State "
    "the real reasons; do not invent. Respond directly without preamble."
)


# ---------------------------------------------------------------------------
# Language detection (cheap heuristic, deterministic)
# ---------------------------------------------------------------------------
_DE = ("kein", "rotes", "licht", "störung", "internet aus", "glasfaser", "ausgefallen", "keine")
_FR = ("panne", "lumière", "pas d'internet", "rouge", "fibre", "coupure", "voyant")


def detect_language(text: str) -> str:
    t = text.lower()
    if any(w in t for w in _DE):
        return "de-DE"
    if any(w in t for w in _FR):
        return "fr-FR"
    return "en-GB"


# ---------------------------------------------------------------------------
# Stub extraction — keyword-driven canned understanding
# ---------------------------------------------------------------------------
def _kw(text: str, *words: str) -> bool:
    t = text.lower()
    return any(w in t for w in words)


def _stub_extract(raw: str, ctx: dict) -> dict:
    downstream = int(ctx.get("downstream_customers", 1))
    backhaul = bool(ctx.get("is_backhaul", False))

    if _kw(raw, "los", "rotes licht", "rotes los", "red light", "lumière rouge", "voyant rouge"):
        issue = {"value": "Connectivity – FTTH LOS Fault", "taxonomy_id": "CONN.OPT.LOS", "confidence": 0.94}
        causes = [
            {"value": "Fibre break", "confidence": 0.55},
            {"value": "ONT optical failure", "confidence": 0.30},
            {"value": "Power failure", "confidence": 0.15},
        ]
        skills = [{"code": "FTTH_CERTIFIED", "confidence": 0.95}, {"code": "OTDR", "confidence": 0.88}]
        parts = [{"code": "FPC-SC-2M", "confidence": 0.85}, {"code": "ONT-XG-440", "confidence": 0.72}]
        priority = {"value": "P1", "confidence": 0.90, "drivers": ["full_outage", "repeat_fault_30d", "residential"]}
        dur = {"value": 105, "range": [90, 120], "confidence": 0.79}
        revenue = "high" if (downstream > 100 or backhaul) else "medium"
    elif _kw(raw, "mpls", "sd-wan", "sdwan", "enterprise circuit", "bgp", "leased line"):
        issue = {"value": "Enterprise – MPLS Circuit Down", "taxonomy_id": "ENT.MPLS.DOWN", "confidence": 0.88}
        causes = [
            {"value": "PE router port failure", "confidence": 0.50},
            {"value": "Last-mile fibre fault", "confidence": 0.35},
            {"value": "Config / BGP session drop", "confidence": 0.15},
        ]
        skills = [{"code": "MPLS", "confidence": 0.92}, {"code": "ENTERPRISE_ROUTING", "confidence": 0.80}]
        parts = [{"code": "SFP-10G-LR", "confidence": 0.70}]
        priority = {"value": "P1", "confidence": 0.86, "drivers": ["enterprise_sla", "full_outage"]}
        dur = {"value": 120, "range": [90, 180], "confidence": 0.72}
        revenue = "high"
    elif _kw(raw, "tower", "5g", "4g", "lte", "rf", "antenna", "site down"):
        issue = {"value": "Mobile – Tower RF Degradation", "taxonomy_id": "MOB.RF.DEGRADE", "confidence": 0.83}
        causes = [
            {"value": "RF module fault", "confidence": 0.45},
            {"value": "Backhaul degradation", "confidence": 0.35},
            {"value": "Power/battery issue", "confidence": 0.20},
        ]
        skills = [{"code": "TOWER_RF", "confidence": 0.90}, {"code": "NR_5G", "confidence": 0.75}]
        parts = [{"code": "RF-JUMPER-1M", "confidence": 0.60}]
        priority = {"value": "P2", "confidence": 0.78, "drivers": ["partial_degradation", "backhaul_risk"]}
        dur = {"value": 150, "range": [120, 240], "confidence": 0.68}
        revenue = "high" if backhaul else "medium"
    elif _kw(raw, "slow", "langsam", "lent", "intermittent", "drops", "instabil"):
        issue = {"value": "Broadband – Intermittent / Slow", "taxonomy_id": "BB.DEGRADE.SLOW", "confidence": 0.71}
        causes = [
            {"value": "Line attenuation / CPE", "confidence": 0.50},
            {"value": "Contention / upstream", "confidence": 0.30},
            {"value": "Wi-Fi local issue", "confidence": 0.20},
        ]
        skills = [{"code": "CPE_CONFIG", "confidence": 0.80}, {"code": "INSTALL_RESIDENTIAL", "confidence": 0.65}]
        parts = [{"code": "CPE-RTR-AX", "confidence": 0.55}]
        priority = {"value": "P3", "confidence": 0.70, "drivers": ["degraded_not_down"]}
        dur = {"value": 75, "range": [45, 100], "confidence": 0.62}
        revenue = "low"
    else:
        issue = {"value": "General – Service Affecting (unclassified)", "taxonomy_id": "GEN.SVC.UNKNOWN", "confidence": 0.55}
        causes = [
            {"value": "Requires diagnosis on site", "confidence": 0.60},
            {"value": "CPE / local fault", "confidence": 0.40},
        ]
        skills = [{"code": "INSTALL_RESIDENTIAL", "confidence": 0.60}]
        parts = [{"code": "CPE-RTR-AX", "confidence": 0.45}]
        priority = {"value": "P3", "confidence": 0.58, "drivers": ["insufficient_detail"]}
        dur = {"value": 90, "range": [60, 120], "confidence": 0.50}
        revenue = "low"

    enterprise_affected = max(0, downstream // 25) if revenue != "low" else 0
    network_impact = {
        "estimated_customers_affected": downstream,
        "enterprise_customers": enterprise_affected,
        "tower_backhaul_impacted": backhaul,
        "revenue_risk": revenue,
    }
    flags = []
    if priority["value"] == "P1":
        flags.append("escalation_candidate")
    if "repeat_fault_30d" in priority.get("drivers", []):
        flags.append("repeat_issue_2x_30d")

    return {
        "issue_type": issue,
        "root_cause_candidates": causes,
        "priority": priority,
        "required_skills": skills,
        "est_duration_min": dur,
        "spare_parts": parts,
        "network_impact": network_impact,
        "repeat_failure_probability": 0.82 if "repeat_issue_2x_30d" in flags else 0.18,
        "flags": flags,
    }


# ---------------------------------------------------------------------------
# Anthropic extraction (tool use, no prefill)
# ---------------------------------------------------------------------------
def _anthropic_extract_factory(model: str) -> Callable[[str, dict], dict]:
    import anthropic

    client = anthropic.Anthropic()  # ANTHROPIC_API_KEY from env

    def _extract(raw: str, ctx: dict) -> dict:
        user = (
            f"Raw work order:\n{raw}\n\n"
            f"Context (JSON):\n{json.dumps(ctx, default=str)[:4000]}"
        )
        last_err: Exception | None = None
        for attempt in range(2):  # one retry, then the agent routes to triage
            try:
                resp = client.messages.create(
                    model=model,
                    max_tokens=1200,
                    system=SYSTEM_PROMPT,
                    tools=[EXTRACT_TOOL],
                    tool_choice={"type": "tool", "name": "emit_understanding"},
                    messages=[{"role": "user", "content": user}],
                )
                block = next(b for b in resp.content if b.type == "tool_use")
                return dict(block.input)
            except Exception as e:  # pragma: no cover - network path
                last_err = e
                log.warning("llm.extract_retry", attempt=attempt, error=str(e))
        raise RuntimeError(f"LLM extraction failed after retry: {last_err}")

    return _extract


def _ollama_extract_factory(host: str, model: str) -> Callable[[str, dict], dict]:
    import httpx

    def _extract(raw: str, ctx: dict) -> dict:  # pragma: no cover - offline path
        prompt = f"{SYSTEM_PROMPT}\n\nWork order: {raw}\nContext: {json.dumps(ctx, default=str)[:2000]}"
        r = httpx.post(
            f"{host}/api/generate",
            json={"model": model, "prompt": prompt, "format": "json", "stream": False},
            timeout=60,
        )
        return json.loads(r.json()["response"])

    return _extract


def build_extract_fn(mode: str, model: str, ollama_host: str = "", ollama_model: str = ""):
    if mode == "anthropic":
        return _anthropic_extract_factory(model)
    if mode == "ollama":
        return _ollama_extract_factory(ollama_host, ollama_model)
    return _stub_extract


# ---------------------------------------------------------------------------
# Explanation (narrates real scores)
# ---------------------------------------------------------------------------
def _stub_explain(facts: dict) -> str:
    name = facts.get("technician_name", "the technician")
    subs = facts.get("sub_scores", {})
    eta = facts.get("eta_mins")
    cat = facts.get("job_category", "the job")
    bits = []
    if subs.get("travel_eta", 0) >= 0.8 and eta is not None:
        bits.append(f"closest qualified engineer (~{eta} min out)")
    if subs.get("performance_tech_ftf", 0) >= 0.85:
        pct = int(round(subs["performance_tech_ftf"] * 100))
        bits.append(f"{pct}% first-time-fix on {cat}")
    if subs.get("sla_risk_margin", 0) >= 0.8:
        bits.append("comfortably inside the restore window")
    elif subs.get("sla_risk_margin", 1) < 0.4:
        bits.append("tight on SLA but the best available")
    if subs.get("network_criticality", 0) >= 0.85:
        bits.append("high network-criticality customer")
    reason = "; ".join(bits) if bits else "best combined score across travel, SLA, and skill fit"
    return f"{name}: {reason}."


def _anthropic_explain_factory(model: str) -> Callable[[dict], str]:
    import anthropic

    client = anthropic.Anthropic()

    def _explain(facts: dict) -> str:  # pragma: no cover - network path
        try:
            resp = client.messages.create(
                model=model,
                max_tokens=160,
                system=EXPLAIN_SYSTEM,
                messages=[{"role": "user", "content": json.dumps(facts, default=str)}],
            )
            return "".join(b.text for b in resp.content if b.type == "text").strip()
        except Exception as e:
            log.warning("llm.explain_fallback", error=str(e))
            return _stub_explain(facts)

    return _explain


def build_explain_fn(model: str, mode: str) -> Callable[[dict], str]:
    if mode == "anthropic":
        return _anthropic_explain_factory(model)
    return _stub_explain
