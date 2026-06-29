"""RAG + Explainability (04-AI §5).

Generates the grounded, plain-language "Why this technician?" narrative. Live structured
facts (distance, load, SLA, objective breakdown) are passed directly — they are computed
fresh, not retrieved. When the LLM is enabled it phrases those facts; otherwise a template
produces the same fact-grounded sentence. Either way, the numbers come from the optimizer.
"""
from __future__ import annotations

import json

from ..config import settings

try:  # optional upgrade
    import anthropic  # type: ignore

    _ANTHROPIC = True
except Exception:  # pragma: no cover
    _ANTHROPIC = False


def _llm_explain(facts: dict) -> str | None:
    if not (settings.llm_enabled and _ANTHROPIC):
        return None
    system = (
        "You explain a field-service dispatch decision to a dispatcher in 2-3 sentences. "
        "Use ONLY the facts provided; cite the real numbers (distance, ETA, FTFR, load, SLA). "
        "Do not invent anything. Be concise and confident."
    )
    try:
        client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        resp = client.messages.create(
            model=settings.agent_model,
            max_tokens=300,
            temperature=0.2,
            system=system,
            messages=[{"role": "user", "content": json.dumps(facts)}],
        )
        return resp.content[0].text.strip()
    except Exception:
        return None


def explain_assignment(facts: dict) -> str:
    """facts: name, skill_name, level, years, travel_min, parts, ftfr, sla_slack_min, load_pct."""
    llm = _llm_explain(facts)
    if llm:
        return llm
    name = facts.get("name", "The technician")
    skill = facts.get("skill_name", "the required skill")
    level = facts.get("level")
    years = facts.get("years")
    travel = facts.get("travel_min")
    parts = facts.get("parts") or []
    ftfr = facts.get("ftfr")
    slack = facts.get("sla_slack_min")
    load = facts.get("load_pct")

    parts_clause = (f"carry {', '.join(parts)} in the van, " if parts else "")
    exp_clause = ""
    if level is not None:
        exp_clause = f"have {skill} at level {level}"
        if years:
            exp_clause += f" ({years:g} yrs experience)"
        exp_clause += ", "
    ftfr_clause = f"and have a {round((ftfr or 0) * 100)}% first-time-fix rate on this kind of fault. " if ftfr else ""
    slack_clause = ""
    if slack is not None:
        slack_clause = f"This leaves ~{round(slack)} min of SLA slack. " if slack > 0 else "SLA is already tight. "
    load_clause = f"They are at {round((load or 0) * 100)}% of today's capacity." if load is not None else ""

    return (f"{name} was selected because they {exp_clause}are ~{travel:g} min away in current traffic, "
            f"{parts_clause}{ftfr_clause}".strip() + " " + slack_clause + load_clause).strip()


def draft_service_report(issue: str, notes: str, parts_used: list[str], checklist: list[dict]) -> str:
    """AI-drafted service report narrative from the tech's notes/photos (Scene 6)."""
    facts = {"issue": issue, "notes": notes, "parts_used": parts_used, "checklist": checklist}
    if settings.llm_enabled and _ANTHROPIC:
        try:
            client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
            system = ("Write a concise, professional field-service report (3-5 sentences) from the "
                      "technician's notes. State the diagnosis, the work performed, parts used, and "
                      "verification. Use ONLY the facts given.")
            resp = client.messages.create(
                model=settings.agent_model, max_tokens=400, temperature=0.3, system=system,
                messages=[{"role": "user", "content": json.dumps(facts)}],
            )
            return resp.content[0].text.strip()
        except Exception:
            pass
    parts_clause = f" Replaced/used: {', '.join(parts_used)}." if parts_used else ""
    passed = [c.get("item") for c in checklist if c.get("result") == "pass"]
    verify = f" Verified: {', '.join(passed)}." if passed else ""
    base = notes.strip() or f"Attended to reported issue: {issue}."
    return (f"Diagnosis: {issue}. {base}{parts_clause}{verify} "
            f"Service completed and confirmed operational with the customer.").strip()


def assistant_query(query: str, context: dict) -> str:
    """Grounded answer for the dispatcher console (04-AI §5.4). LLM phrases the context facts."""
    if settings.llm_enabled and _ANTHROPIC:
        try:
            client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
            system = ("You are FieldMind's dispatch copilot. Answer using ONLY the provided "
                      "operational context (live, grounded facts). Be concise and actionable.")
            resp = client.messages.create(
                model=settings.agent_model, max_tokens=500, temperature=0.2, system=system,
                messages=[{"role": "user", "content": json.dumps({"question": query, "context": context})}],
            )
            return resp.content[0].text.strip()
        except Exception:
            pass
    # template fallback
    risks = context.get("sla_risks", [])
    lines = [f"{len(risks)} job(s) trending toward SLA breach this period."]
    for r in risks[:5]:
        lines.append(f" • {r['wo_number']} ({r['priority']}) — risk {int(r['sla_risk']*100)}%, "
                     f"recommend {r.get('recommended_action', 'review')}.")
    summ = context.get("summary")
    if summ:
        lines.append(summ)
    return "\n".join(lines)
