"""Generate the FieldMind Concept & Requirements Document (FieldMind_Concept_Document.docx).

A client/CTO-facing document grounded in the actual implementation: scope,
functional + non-functional requirements, solution architecture, data model,
integrations, security/compliance, delivery plan, and acceptance criteria.

    pip install python-docx
    python build_concept_doc.py
"""
from __future__ import annotations

import os

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

TEAL = RGBColor(0x0F, 0x76, 0x6E)
DARK = RGBColor(0x0B, 0x54, 0x4E)
SLATE = RGBColor(0x33, 0x41, 0x55)
GREY = RGBColor(0x64, 0x74, 0x8B)

doc = Document()

# base styles
normal = doc.styles["Normal"]
normal.font.name = "Segoe UI"
normal.font.size = Pt(10.5)
normal.font.color.rgb = SLATE

for h, sz in [("Heading 1", 16), ("Heading 2", 13), ("Heading 3", 11.5)]:
    st = doc.styles[h]
    st.font.name = "Segoe UI"
    st.font.size = Pt(sz)
    st.font.color.rgb = TEAL if h == "Heading 1" else DARK
    st.font.bold = True


def h1(t):
    doc.add_heading(t, level=1)


def h2(t):
    doc.add_heading(t, level=2)


def h3(t):
    doc.add_heading(t, level=3)


def para(t, bold=False, italic=False, size=10.5, color=None):
    p = doc.add_paragraph()
    r = p.add_run(t)
    r.bold = bold
    r.italic = italic
    r.font.size = Pt(size)
    if color:
        r.font.color.rgb = color
    return p


def bullet(t, sub=False):
    p = doc.add_paragraph(style="List Bullet" if not sub else "List Bullet 2")
    p.add_run(t)
    return p


def numbered(t):
    doc.add_paragraph(t, style="List Number")


def table(headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.style = "Light Grid Accent 1"
    for j, htext in enumerate(headers):
        c = t.rows[0].cells[j]
        c.text = ""
        run = c.paragraphs[0].add_run(htext)
        run.bold = True
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        shade(c, "0F766E")
    for row in rows:
        cells = t.add_row().cells
        for j, val in enumerate(row):
            cells[j].text = ""
            run = cells[j].paragraphs[0].add_run(str(val))
            run.font.size = Pt(9.5)
    return t


def shade(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = tcPr.makeelement(qn("w:shd"), {qn("w:fill"): hex_color})
    tcPr.append(shd)


def hr():
    doc.add_paragraph("_" * 60).runs[0].font.color.rgb = GREY


# ===========================================================================
# TITLE PAGE
# ===========================================================================
t = doc.add_paragraph()
t.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = t.add_run("((•)) FieldMind")
r.bold = True
r.font.size = Pt(30)
r.font.color.rgb = TEAL

st = doc.add_paragraph()
st.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = st.add_run("Concept & Requirements Document")
r.font.size = Pt(20)
r.font.color.rgb = DARK
r.bold = True

st = doc.add_paragraph()
st.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = st.add_run("AI-Powered Field Service Optimization & Dispatch for Telecom")
r.font.size = Pt(13)
r.font.color.rgb = GREY

for _ in range(2):
    doc.add_paragraph()

table(
    ["Field", "Value"],
    [
        ["Document", "Concept & Requirements Document"],
        ["Product", "FieldMind — AI Dispatch for Telecom Field Service"],
        ["Prepared by", "Motiveminds Consulting"],
        ["Audience", "Client business stakeholders, CTO & engineering leadership"],
        ["Status", "Proof-of-Concept delivered; production-ready engineering baseline"],
        ["Version", "1.0"],
        ["Classification", "Confidential"],
    ],
)
doc.add_page_break()

# ===========================================================================
# 1. EXECUTIVE SUMMARY
# ===========================================================================
h1("1. Executive Summary")
para(
    "FieldMind is an AI-powered field-service optimization and dispatch platform for telecom operators. It carries "
    "every work order through three stages — Understanding, Dispatch and Reschedule — and adds NOC alarm "
    "correlation so that a mass outage is recognised as a single incident rather than dozens of duplicate tickets."
)
para(
    "The platform's defining design principle is the separation of language from decision-making: a Large Language "
    "Model (Anthropic Claude) reads and explains, while a deterministic constraint solver makes the actual dispatch "
    "and reschedule decisions. This makes every decision fast (sub-second), reproducible, low-cost and — critically "
    "for a regulated European buyer — fully auditable."
)
para(
    "A complete proof-of-concept has been built and verified: three AI agents, the deterministic optimizer, NOC "
    "correlation, two background workers, a dispatcher dashboard (six screens), an installable technician PWA, KPI "
    "and decision-audit views, automated tests, database migrations, authentication, and a one-command "
    "containerized deployment. This document defines the concept, the requirements, and the path to production."
)

h2("1.1 Business value at a glance")
table(
    ["Metric", "Baseline (manual)", "With FieldMind (illustrative)", "Driver"],
    [
        ["SLA compliance", "82%", "95%", "Predictive SLA-risk in the score"],
        ["First-time-fix rate", "78%", "90%", "Right-skilled engineer every time"],
        ["Dispatch decision time", "~15 min", "~28 sec", "Solver replaces manual triage"],
        ["Travel index", "1.00", "0.82", "Optimised routing"],
        ["Tickets per mass outage", "~50", "1", "NOC alarm correlation"],
        ["Truck-roll cost saved", "—", "up to €34,500 / month / region", "Fewer + better-targeted trucks"],
    ],
)
para(
    "Illustrative figures are computed by the platform's own KPI engine on representative volumes and published "
    "industry truck-roll economics (€150–600 per roll; ~1 in 3 dispatches needs a second visit). They are modelled, "
    "transparent, and re-computed from live data — not fabricated customer results.",
    italic=True, size=9, color=GREY,
)
doc.add_page_break()

# ===========================================================================
# 2. PROBLEM STATEMENT
# ===========================================================================
h1("2. Problem Statement & Business Drivers")
h2("2.1 The current state (AS-IS)")
for b in [
    "Work orders arrive across many channels (web form, IVR, email, chatbot, NOC alarm), in mixed languages and "
    "mixed quality — missing addresses, vague symptoms, and inflated 'urgent' flags.",
    "Dispatchers manually read, classify, prioritise and assign each ticket — slow, inconsistent, and unscalable.",
    "Skill/zone/parts mismatches send the wrong engineer, causing wasted truck rolls and repeat visits.",
    "SLA breaches are detected after they happen rather than predicted and prevented.",
    "A single physical fault (e.g. a fibre cut) generates a storm of alarms and tickets, each dispatched separately.",
    "Re-planning after a disruption (a decline, an absence, an emergency) is a manual scramble.",
    "Dispatch decisions are opaque — not reproducible and not defensible to an auditor or works council.",
]:
    bullet(b)

h2("2.2 Business drivers")
for b in [
    "Cost: truck rolls and repeat visits are a major, controllable operating cost in a high-capex industry.",
    "Service quality: SLA penalties and churn follow missed restoration windows.",
    "Scale & labour: senior dispatchers and certified engineers are scarce; volume keeps rising.",
    "Regulation: the EU AI Act and GDPR require human-overseen, auditable automated decisions affecting workers.",
]:
    bullet(b)
doc.add_page_break()

# ===========================================================================
# 3. SOLUTION OVERVIEW
# ===========================================================================
h1("3. Solution Overview")
para(
    "FieldMind is a single platform with one shared decision engine and three triggers. The core architectural rule "
    "is absolute: the LLM handles language; a deterministic solver handles math. The LLM is never in the scoring or "
    "assignment path."
)
h2("3.1 Capability map")
table(
    ["Capability", "What it does"],
    [
        ["Multi-channel intake", "Normalises every order (web/ivr/email/chatbot/noc) into one schema."],
        ["Agent 1 — Understanding", "LLM reads raw text → issue type, priority+drivers, skills, parts, network impact, SLA, routing."],
        ["Agent 2 — Dispatch", "Hard feasibility filter → weighted scoring → solver ranking → grounded explanation → slot lock."],
        ["Agent 3 — Reschedule", "On disruption, re-optimises the affected slice and offers genuine trade-off options."],
        ["NOC correlation", "Fuses co-located, co-timed alarms + tickets into one major incident."],
        ["Technician PWA", "Accept/decline, status stepper, parts checklist, outcome capture, optional GPS."],
        ["KPIs & decision audit", "Before/after KPIs, truck-roll savings, and a replayable audit trail per decision."],
        ["Auth & RBAC", "JWT + bcrypt; roles dispatcher / technician / admin."],
    ],
)

h2("3.2 Why the language/decision split matters")
for b in [
    "Speed: the solver returns a decision in sub-second time; only a short explanation costs LLM tokens.",
    "Reproducibility: the same inputs always produce the same decision (fixed seed) — no drift between runs.",
    "Cost: dispatch is effectively free per decision; LLM spend is bounded to extraction and short explanations.",
    "Auditability: the explanation narrates a real computed score, so 'explainable AI' is literally true here.",
]:
    bullet(b)
doc.add_page_break()

# ===========================================================================
# 4. SCOPE
# ===========================================================================
h1("4. Scope")
h2("4.1 In scope (delivered POC)")
for b in [
    "The three agents end-to-end on synthetic data.",
    "NOC alarm correlation and major-incident detection.",
    "Six dispatcher screens and the technician PWA.",
    "KPIs, truck-roll economics and the decision-audit log.",
    "Assignment state machine, slot locking, idempotent intake.",
    "Per-job (greedy) dispatch, single metropolitan region, Claude API for the LLM (with an offline stub).",
    "Auth/RBAC, Alembic migrations, observability and security middleware, containerized deployment, automated tests.",
]:
    bullet(b)

h2("4.2 Out of scope (named roadmap)")
for b in [
    "Fleet-wide / global batch optimization across the whole board.",
    "Predictive maintenance, multi-technician crew dispatch, weather/traffic intelligence, executive copilot.",
    "Live OSS/NOC/CRM/telephony/email intake integrations and real customer data.",
    "Production observability stack and managed cloud hosting (defined, not yet provisioned).",
]:
    bullet(b)
doc.add_page_break()

# ===========================================================================
# 5. PERSONAS
# ===========================================================================
h1("5. Personas & Roles")
table(
    ["Role", "Goals", "Key screens / actions"],
    [
        ["Dispatcher", "Triage the queue, confirm AI picks, handle disruptions.", "Queue, Understanding, Dispatch, Schedule, Incidents, Metrics."],
        ["Field technician", "Receive jobs, accept/decline, report status & outcome.", "Technician PWA (job list, detail, status stepper, outcome)."],
        ["Operations manager / admin", "Oversee KPIs, audit decisions, manage access.", "Metrics + audit, all dispatcher screens, admin role."],
        ["NOC operator (future)", "See correlated incidents, not raw alarm noise.", "Incidents view."],
    ],
)
doc.add_page_break()

# ===========================================================================
# 6. FUNCTIONAL REQUIREMENTS
# ===========================================================================
h1("6. Functional Requirements")

h2("FR-1 — Multi-channel intake")
bullet("Accept work orders tagged web | ivr | email | chatbot | noc, normalised to one schema.")
bullet("Honour an Idempotency-Key so re-posting the same order yields exactly one record.")
bullet("Acceptance: a single seed produces orders on all five channels; posting the same order twice yields one row.")

h2("FR-2 — Agent 1: Work Order Understanding")
bullet("Extract, per field with a confidence score: issue type (taxonomy id), ranked root causes, priority P1–P4 "
       "with drivers, required skills, estimated duration, recommended parts, repeat-failure probability, network "
       "impact, dispatch-readiness, and a routing decision (auto / review / triage).")
bullet("Multilingual (DE/FR/EN). RAG-grounded over historical tickets, the fault KB, parts catalogue and skills taxonomy.")
bullet("SLA target is derived from the policy table by (tier, priority) — never from the LLM.")
bullet("Acceptance: a German LOS ticket returns CONN.OPT.LOS, P1 with drivers, FTTH/OTDR skills, an ONT/patch-cord "
       "parts suggestion, and a routing decision consistent with its confidence.")

h2("FR-3 — Agent 2: Intelligent Dispatch")
bullet("Feasibility filter (certified skill, service zone, on shift, primary part) eliminates ineligible engineers.")
bullet("Score survivors on six normalised objectives: travel/ETA, SLA-risk margin, network criticality, workload "
       "balance, technology-specific first-time-fix, and skill proficiency.")
bullet("Rank with a solver; compute a margin-based confidence; Claude explains the top pick from the real scores.")
bullet("Confirming acquires a Redis lock and a unique DB index to prevent double-booking; a 409 triggers re-dispatch.")
bullet("Acceptance: the console shows 'N of M eligible', a ranked list with real sub-scores and a grounded reason; "
       "a non-certified engineer is never returned; two parallel confirms on one slot yield one success and one 409.")

h2("FR-4 — Agent 3: Dynamic Rescheduling")
bullet("Detect disruptions (emergency, decline, no-ack, delay, absence, overrun, traffic).")
bullet("Re-optimise the affected slice under three weight profiles and present 2–3 distinct, narrated trade-off options.")
bullet("On decline/no-ack, optionally auto-reassign to the next-best eligible engineer; otherwise return the job to the queue.")
bullet("Acceptance: an injected emergency yields option(s) on the board; applying one re-plans and re-notifies; a "
       "decline visibly fires the reassignment path.")

h2("FR-5 — NOC Alarm Correlation")
bullet("Group alarms + work orders by zone + time window (+ topology) into a shared parent incident.")
bullet("Raise a major-incident flag at a threshold (>=5 alarms, or >=3 with a linked P1).")
bullet("Acceptance: the seeded co-located cluster collapses into ONE parent incident shown as 'major incident detected'.")

h2("FR-6 — Technician PWA")
bullet("Installable mobile web app: accept/decline a proposed job, advance status (en route → on site → completed), "
       "review required skills and parts-to-load, and record the outcome (first-time-fix, rating).")
bullet("Optional, opt-in GPS reporting feeds the disruption detector; a decline emits a disruption event.")
bullet("Acceptance: declining a job visibly triggers reassignment; completing one writes an outcome row.")

h2("FR-7 — KPIs, Outcomes & Decision Audit")
bullet("On completion, capture first-time-fix, actual vs estimated duration, SLA met, customer rating.")
bullet("Every agent decision logs inputs, candidate scores, the chosen option and the human action.")
bullet("Dashboard shows before/after KPIs, truck-roll cost saved, and a replayable recent-decisions list.")

h2("FR-8 — Authentication & RBAC")
bullet("JWT-based login with bcrypt-hashed credentials; roles dispatcher / technician / admin.")
bullet("Acceptance: a technician token cannot reach dispatcher-only endpoints.")
doc.add_page_break()

# ===========================================================================
# 7. ARCHITECTURE
# ===========================================================================
h1("7. Solution Architecture")
para(
    "The architecture is layered and follows five non-negotiable principles: (1) probabilistic and deterministic "
    "layers are separated; (2) one model provider (Claude); (3) hard constraints filter before soft objectives "
    "optimise; (4) Agents 2 and 3 are one engine with two triggers; (5) anything real-time is event-driven."
)
h2("7.1 Layers")
table(
    ["Layer", "Responsibility", "POC technology", "Production target"],
    [
        ["Client", "Dispatcher dashboard + technician PWA", "React 18 + Vite + TypeScript + Tailwind", "Same, served via CDN/managed host"],
        ["Edge / API", "Async API, auth, rate limit, contracts", "FastAPI + Pydantic v2", "+ API gateway / load balancer"],
        ["Orchestration", "Agent pipelines (small testable nodes)", "Python services / LangGraph-style", "Same"],
        ["Reasoning (LLM)", "Read & explain (language only)", "Claude Sonnet 4.6 / Haiku 4.5 (stub offline)", "Same"],
        ["Decision core", "Feasibility + scoring + assignment", "SciPy (Hungarian); OR-Tools optional", "OR-Tools CP-SAT fleet-wide"],
        ["Data", "System of record, cache, vectors, events", "PostgreSQL, Redis, ChromaDB", "Managed Postgres, Redis, pgvector"],
        ["Event bus", "Real-time disruption substrate", "Redis pub/sub", "Azure Service Bus / Kafka"],
        ["Integration", "Maps + intake adapters", "Haversine fallback; synthetic intake", "Google Maps; live CRM/OSS/NOC feeds"],
    ],
)
h2("7.2 The two flows")
para("Request/response (dispatch): client → API → agent graph → (Claude for language, solver for the decision, "
     "Maps/RAG for inputs) → Postgres write + audit → response. Synchronous, sub-second on the solver.")
para("Event-driven (reschedule): GPS/SLA timers/declines/emergencies publish to the event bus → a worker detects a "
     "disruption crossing a threshold → re-invokes the optimizer over the affected slice → produces options and "
     "re-notifies. Asynchronous and continuous.")
doc.add_page_break()

# ===========================================================================
# 8. DATA MODEL
# ===========================================================================
h1("8. Data Model (overview)")
para("PostgreSQL is the system of record. All timestamps are stored in UTC. Core entities:")
table(
    ["Entity", "Purpose"],
    [
        ["customers / sites", "Account tier and physical location (zone, geo, equipment, downstream-customer count)."],
        ["technicians / technician_skills / van_inventory", "Workforce: home base, shift, certifications, proficiency, per-technology FTF, parts on van."],
        ["skills / parts_catalog / sla_policies / criticality_weights", "Reference taxonomies and the rule tables that own SLA and criticality."],
        ["work_orders", "The ticket + Agent 1 understanding (JSON) + routing + parent incident link."],
        ["assignments", "The dispatch state machine with slot-lock constraints."],
        ["network_alarms", "Alarm feed (synthetic for the POC) for correlation."],
        ["disruption_events / reschedule_runs", "Agent 3 inputs and produced options."],
        ["outcomes", "First-time-fix, actual duration, SLA met, rating — the learning loop."],
        ["decision_audit", "Inputs, scores, chosen option, human action — the compliance record."],
        ["users", "Auth principals with bcrypt-hashed credentials and roles."],
    ],
)
para("Schema changes are managed exclusively through Alembic migrations; a CI drift guard fails the build if the "
     "models and migrations diverge.", italic=True, size=9, color=GREY)
doc.add_page_break()

# ===========================================================================
# 9. INTEGRATIONS
# ===========================================================================
h1("9. Integration Requirements")
table(
    ["Integration", "POC", "Production"],
    [
        ["Intake (CRM / portal)", "Synthetic seed + intake API", "Webhook/adapter into the same normalised schema"],
        ["NOC / OSS alarms", "Synthetic alarm clusters", "Live streaming alarm feed"],
        ["Telephony / IVR", "Synthetic transcripts", "Speech-to-text adapter"],
        ["Email / chatbot", "Synthetic logs", "Mailbox / chat-platform adapters"],
        ["Maps / ETA", "Haversine fallback (offline)", "Google Maps Distance Matrix, Redis-cached"],
        ["LLM", "Claude API or offline stub/Ollama", "Claude API (EU data handling)"],
        ["Identity", "Local JWT + bcrypt", "Managed IdP / SSO (e.g. Azure AD)"],
    ],
)
para("All third-party content is treated as data, not instructions; PII is stripped/tokenised before anything "
     "reaches the model.", italic=True, size=9, color=GREY)
doc.add_page_break()

# ===========================================================================
# 10. NON-FUNCTIONAL REQUIREMENTS
# ===========================================================================
h1("10. Non-Functional Requirements")
table(
    ["Area", "Requirement"],
    [
        ["Performance", "Dispatch decision returns sub-second on cached ETAs; Agent-1 extraction within a few seconds."],
        ["Determinism", "Fixed optimizer seed; identical inputs yield byte-identical assignments."],
        ["Availability", "Stateless API horizontally scalable; liveness (/health) and readiness (/ready) probes."],
        ["Security", "JWT + bcrypt + RBAC; env-only secrets; CORS lockdown; security headers; optional rate limiting."],
        ["Privacy & compliance", "EU data residency; PII stripping; human override on every decision; full audit log."],
        ["Observability", "Structured JSON logs with per-request id; consistent error envelope; metrics-ready."],
        ["Reliability", "Idempotent intake/assignment; Redis reconnect with backoff; Maps haversine fallback."],
        ["Maintainability", "Typed contracts (Pydantic v2); pure, unit-tested decision core; Alembic migrations; CI."],
        ["Testability", "Five test layers: unit, bug-guard tripwires, API integration, worker, E2E smoke."],
    ],
)
doc.add_page_break()

# ===========================================================================
# 11. SECURITY & COMPLIANCE
# ===========================================================================
h1("11. Security, Privacy & EU Compliance")
para("Technician GPS and performance data is worker personal data. In a European (especially German) deployment "
     "this brings works-council co-determination on employee monitoring on top of GDPR and the EU AI Act's "
     "human-oversight requirements. FieldMind treats this as product surface, not an afterthought:")
for b in [
    "EU data residency via EU-region managed services.",
    "DPIA-ready data flows with PII stripped/tokenised before the model sees anything.",
    "Human override on every automated decision, prominent in the UI.",
    "Full decision audit logging — inputs, scores, chosen option, operator action — as AI Act evidence.",
    "Worker-data transparency suitable for a works-council conversation.",
    "Authentication (JWT + bcrypt), role-based access control, and secrets sourced only from the environment.",
]:
    bullet(b)
doc.add_page_break()

# ===========================================================================
# 12. DELIVERY ROADMAP
# ===========================================================================
h1("12. Delivery Roadmap & Phasing")
table(
    ["Phase", "Outcome", "Indicative duration"],
    [
        ["0 — Proof of Concept (DONE)", "Full loop on synthetic data, demonstrable on a laptop.", "Delivered"],
        ["1 — Proof of Value", "One metro region, anonymised real ticket shapes, agreed success metric.", "4–6 weeks"],
        ["2 — Production pilot", "EU cloud deployment, first live intake adapter (e.g. NOC), managed datastores.", "2–3 months"],
        ["3 — Scale & extend", "Additional regions; durable event bus; fleet-wide optimization.", "Ongoing"],
        ["4 — Roadmap agents", "Predictive maintenance, multi-crew, weather, executive copilot.", "Ongoing"],
    ],
)
para("Roadmap items are additive on the same decision core and event substrate — extension, not re-build.",
     italic=True, size=9, color=GREY)
doc.add_page_break()

# ===========================================================================
# 13. ASSUMPTIONS, DEPENDENCIES, RISKS
# ===========================================================================
h1("13. Assumptions, Dependencies & Risks")
h2("13.1 Assumptions")
for b in [
    "The client can provide anonymised representative ticket shapes for the Proof of Value.",
    "An EU-region cloud subscription is available for the production pilot.",
    "Telecom skill/zone/parts reference data can be supplied or modelled.",
]:
    bullet(b)
h2("13.2 Dependencies")
for b in [
    "LLM provider (Anthropic Claude) for extraction/explanation; an offline stub exists as a fallback.",
    "Maps provider for production ETAs; a haversine fallback exists for offline/zero-cost operation.",
    "Source intake systems (CRM, OSS/NOC, telephony, email) for live data in production.",
]:
    bullet(b)
h2("13.3 Risks & mitigations")
table(
    ["Risk", "Mitigation"],
    [
        ["LLM latency/variance on stage", "Pre-warm + cache live-subset responses; deterministic stub fallback."],
        ["Maps quota / connectivity", "Redis-cached ETAs + built-in haversine fallback."],
        ["Over-tight constraints eliminate everyone", "Explicit 'no eligible technician — relax constraint X' state."],
        ["Double-booking under load", "Redis slot lock + unique DB index; 409 → automatic re-dispatch."],
        ["Event bus durability (POC)", "Re-platform Redis pub/sub to Service Bus/Kafka for production."],
        ["Regulatory scrutiny", "Decision audit + human override designed in from day one."],
    ],
)
doc.add_page_break()

# ===========================================================================
# 14. ACCEPTANCE CRITERIA
# ===========================================================================
h1("14. Acceptance Criteria (POC)")
for n in [
    "A German LOS ticket is understood as CONN.OPT.LOS, P1, with FTTH/OTDR skills and a sensible routing decision.",
    "Dispatch shows 'N of M eligible', real sub-scores, and a grounded one-line explanation; ineligible engineers never appear.",
    "Confirming an assignment locks the slot; a competing confirm returns 409 and re-dispatches.",
    "Declining from the technician app fires a disruption event and reassigns (or returns the job to the queue).",
    "An injected emergency produces reschedule option(s); applying one updates the board.",
    "A seeded co-located alarm cluster collapses into ONE major incident.",
    "The metrics view shows before/after KPIs, truck-roll savings, and a replayable decision audit.",
    "The full stack runs from one command; automated tests pass; migrations apply with no model drift.",
]:
    numbered(n)
doc.add_page_break()

# ===========================================================================
# 15. GLOSSARY
# ===========================================================================
h1("15. Glossary")
table(
    ["Term", "Meaning"],
    [
        ["Work order / ticket", "A request for field service, from any channel."],
        ["Agent 1 / 2 / 3", "Understanding / Dispatch / Reschedule pipelines."],
        ["Feasibility filter", "Hard constraints that eliminate ineligible engineers before scoring."],
        ["First-time-fix (FTF)", "A job resolved in a single visit — the key cost lever."],
        ["Truck roll", "A dispatched field visit; the main controllable operating cost."],
        ["NOC correlation", "Fusing alarms + tickets into a single incident."],
        ["RBAC", "Role-based access control (dispatcher / technician / admin)."],
        ["SLA", "Service-level agreement: contractual response/restore windows."],
        ["PWA", "Progressive Web App — an installable mobile web app."],
        ["Decision audit", "The logged record of every automated decision for compliance."],
    ],
)

doc.add_paragraph()
para("— End of document —", italic=True, color=GREY)

out = os.path.join(os.path.dirname(__file__), "FieldMind_Concept_Document.docx")
doc.save(out)
print("Wrote", out)
