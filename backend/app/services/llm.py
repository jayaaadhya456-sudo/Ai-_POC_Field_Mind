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


def _match_rule(raw: str, domain):
    """First domain rule whose keywords appear in the text, else the fallback rule."""
    for rule in domain.extract_rules:
        if _kw(raw, *rule.keywords):
            return rule
    return domain.fallback_rule


def _stub_extract(raw: str, ctx: dict) -> dict:
    """Deterministic, keyword-driven understanding for the active domain pack.

    The pack supplies the keyword->understanding rules and the impact model; the
    flag/repeat logic and the contract shape are domain-neutral. Behaviour for
    DOMAIN=telecom is identical to the original hand-written branches.
    """
    from app.domains import get_domain

    domain = get_domain()
    rule = _match_rule(raw, domain)

    priority = {**rule.priority, "drivers": list(rule.priority.get("drivers", []))}
    flags: list[str] = []
    if priority["value"] == "P1":
        flags.append("escalation_candidate")
    if "repeat_fault_30d" in priority.get("drivers", []):
        flags.append("repeat_issue_2x_30d")

    extracted = {
        "issue_type": dict(rule.issue),
        "root_cause_candidates": [dict(c) for c in rule.causes],
        "priority": priority,
        "required_skills": [dict(s) for s in rule.skills],
        "est_duration_min": {**rule.duration, "range": list(rule.duration.get("range", []))},
        "spare_parts": [dict(p) for p in rule.parts],
        "repeat_failure_probability": 0.82 if "repeat_issue_2x_30d" in flags else 0.18,
        "flags": flags,
        "_revenue_rule": rule.revenue_rule,
    }

    imp = domain.impact_fn(extracted, ctx)
    extracted.pop("_revenue_rule", None)
    extracted["impact"] = imp["impact"]
    extracted["network_impact"] = imp["network_impact"]
    return extracted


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
