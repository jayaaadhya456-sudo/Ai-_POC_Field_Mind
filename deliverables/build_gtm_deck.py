"""Generate the FieldMind Go-to-Market deck (FieldMind_GTM_Deck.pptx).

Content is grounded in the actual product (3 agents, deterministic optimizer, NOC
correlation, technician PWA, KPI + audit) and the documented economics. Projected
ROI figures are labelled illustrative and modelled on published industry
benchmarks — not fabricated customer results.

    pip install python-pptx
    python build_gtm_deck.py
"""
from __future__ import annotations

import os

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

# --- brand palette ----------------------------------------------------------
TEAL = RGBColor(0x0F, 0x76, 0x6E)
DARK = RGBColor(0x0B, 0x54, 0x4E)
SLATE = RGBColor(0x33, 0x41, 0x55)
GREY = RGBColor(0x64, 0x74, 0x8B)
LIGHT = RGBColor(0xF1, 0xF5, 0xF9)
AMBER = RGBColor(0xF5, 0x9E, 0x0B)
ROSE = RGBColor(0xE1, 0x1D, 0x48)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
EMER = RGBColor(0x05, 0x96, 0x69)

W, H = Inches(13.333), Inches(7.5)

prs = Presentation()
prs.slide_width = W
prs.slide_height = H
BLANK = prs.slide_layouts[6]


def _txt(holder, text, size, color, bold=False, align=PP_ALIGN.LEFT):
    # accept either a shape (use its text_frame) or a text_frame directly
    tf = holder.text_frame if hasattr(holder, "text_frame") else holder
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    r.font.name = "Segoe UI"
    return p


def _rect(slide, x, y, w, h, color):
    sh = slide.shapes.add_shape(1, x, y, w, h)  # 1 = rectangle
    sh.fill.solid()
    sh.fill.fore_color.rgb = color
    sh.line.fill.background()
    sh.shadow.inherit = False
    return sh


def _footer(slide, n):
    box = slide.shapes.add_textbox(Inches(0.5), Inches(7.05), Inches(12.3), Inches(0.35))
    p = box.text_frame.paragraphs[0]
    r = p.add_run()
    r.text = f"FieldMind — AI Dispatch for Telecom Field Service   ·   Motiveminds Consulting   ·   {n}"
    r.font.size = Pt(9)
    r.font.color.rgb = GREY
    r.font.name = "Segoe UI"


_slideno = [0]


def _title_bar(slide, title, kicker=None):
    _rect(slide, 0, 0, W, Inches(1.25), TEAL)
    tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.28), Inches(12.1), Inches(0.8))
    tf = tb.text_frame
    tf.word_wrap = True
    if kicker:
        p0 = tf.paragraphs[0]
        rk = p0.add_run(); rk.text = kicker.upper()
        rk.font.size = Pt(11); rk.font.bold = True; rk.font.color.rgb = RGBColor(0xC7, 0xEE, 0xE9)
        rk.font.name = "Segoe UI"
        p = tf.add_paragraph()
    else:
        p = tf.paragraphs[0]
    r = p.add_run(); r.text = title
    r.font.size = Pt(26); r.font.bold = True; r.font.color.rgb = WHITE; r.font.name = "Segoe UI"


def add_notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def slide_title(title, subtitle, tagline):
    s = prs.slides.add_slide(BLANK)
    _rect(s, 0, 0, W, H, TEAL)
    _rect(s, 0, Inches(4.6), W, Inches(0.08), AMBER)
    # logo mark
    box = s.shapes.add_textbox(Inches(0.8), Inches(1.4), Inches(11.7), Inches(1.0))
    _txt(box.text_frame, "((•)) FieldMind", 20, RGBColor(0xC7, 0xEE, 0xE9), bold=True)
    box = s.shapes.add_textbox(Inches(0.8), Inches(2.4), Inches(11.7), Inches(1.6))
    _txt(box.text_frame, title, 44, WHITE, bold=True)
    box = s.shapes.add_textbox(Inches(0.8), Inches(4.8), Inches(11.7), Inches(0.7))
    _txt(box.text_frame, subtitle, 22, RGBColor(0xC7, 0xEE, 0xE9))
    box = s.shapes.add_textbox(Inches(0.8), Inches(5.6), Inches(11.7), Inches(1.2))
    _txt(box.text_frame, tagline, 15, RGBColor(0x9F, 0xD8, 0xD2))
    return s


def slide_section(title, sub=""):
    s = prs.slides.add_slide(BLANK)
    _rect(s, 0, 0, W, H, DARK)
    _rect(s, Inches(0.8), Inches(3.0), Inches(1.6), Inches(0.12), AMBER)
    box = s.shapes.add_textbox(Inches(0.8), Inches(3.2), Inches(11.7), Inches(1.4))
    _txt(box.text_frame, title, 34, WHITE, bold=True)
    if sub:
        box = s.shapes.add_textbox(Inches(0.8), Inches(4.5), Inches(11.7), Inches(1.0))
        _txt(box.text_frame, sub, 16, RGBColor(0xC7, 0xEE, 0xE9))
    return s


def slide_bullets(title, bullets, kicker=None, notes=None):
    _slideno[0] += 1
    s = prs.slides.add_slide(BLANK)
    _title_bar(s, title, kicker)
    box = s.shapes.add_textbox(Inches(0.7), Inches(1.6), Inches(11.9), Inches(5.2))
    tf = box.text_frame
    tf.word_wrap = True
    first = True
    for item in bullets:
        if isinstance(item, tuple):
            text, level = item
        else:
            text, level = item, 0
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.level = level
        bullet = "▸ " if level == 0 else "– "
        r = p.add_run(); r.text = bullet + text
        r.font.size = Pt(18 - level * 2)
        r.font.bold = (level == 0)
        r.font.color.rgb = SLATE if level == 0 else GREY
        r.font.name = "Segoe UI"
        p.space_after = Pt(8)
        p.level = level
    _footer(s, _slideno[0] + 1)
    if notes:
        add_notes(s, notes)
    return s


def slide_stats(title, stats, kicker=None, notes=None):
    _slideno[0] += 1
    s = prs.slides.add_slide(BLANK)
    _title_bar(s, title, kicker)
    n = len(stats)
    cols = min(n, 3)
    rows = (n + cols - 1) // cols
    cw = Inches(3.9)
    ch = Inches(2.2)
    gap = Inches(0.25)
    total_w = cols * cw + (cols - 1) * gap
    startx = (W - total_w) / 2
    starty = Inches(1.8)
    for i, (big, label, color) in enumerate(stats):
        rr = i // cols
        cc = i % cols
        x = startx + cc * (cw + gap)
        y = starty + rr * (ch + gap)
        card = _rect(s, x, y, cw, ch, LIGHT)
        tb = s.shapes.add_textbox(x, y + Inches(0.35), cw, Inches(1.0))
        _txt(tb, big, 40, color, bold=True, align=PP_ALIGN.CENTER)
        tb2 = s.shapes.add_textbox(x + Inches(0.2), y + Inches(1.35), cw - Inches(0.4), Inches(0.7))
        _txt(tb2, label, 13, SLATE, align=PP_ALIGN.CENTER)
    _footer(s, _slideno[0] + 1)
    if notes:
        add_notes(s, notes)
    return s


def slide_twocol(title, lhead, lbul, rhead, rbul, lcolor=TEAL, rcolor=ROSE, kicker=None, notes=None):
    _slideno[0] += 1
    s = prs.slides.add_slide(BLANK)
    _title_bar(s, title, kicker)
    for (head, bul, color, x) in [(lhead, lbul, lcolor, Inches(0.6)), (rhead, rbul, rcolor, Inches(6.9))]:
        _rect(s, x, Inches(1.6), Inches(5.85), Inches(0.6), color)
        hb = s.shapes.add_textbox(x + Inches(0.15), Inches(1.66), Inches(5.55), Inches(0.5))
        _txt(hb, head, 15, WHITE, bold=True)
        bb = s.shapes.add_textbox(x + Inches(0.1), Inches(2.4), Inches(5.7), Inches(4.3))
        tf = bb.text_frame; tf.word_wrap = True
        first = True
        for item in bul:
            p = tf.paragraphs[0] if first else tf.add_paragraph()
            first = False
            r = p.add_run(); r.text = "• " + item
            r.font.size = Pt(13.5); r.font.color.rgb = SLATE; r.font.name = "Segoe UI"
            p.space_after = Pt(7)
    _footer(s, _slideno[0] + 1)
    if notes:
        add_notes(s, notes)
    return s


def slide_table(title, headers, rows, kicker=None, notes=None, colw=None):
    _slideno[0] += 1
    s = prs.slides.add_slide(BLANK)
    _title_bar(s, title, kicker)
    nrows = len(rows) + 1
    ncols = len(headers)
    tbl_w = Inches(12.1)
    tbl_h = Inches(0.5) * nrows
    gx = s.shapes.add_table(nrows, ncols, Inches(0.6), Inches(1.7), tbl_w, tbl_h).table
    if colw:
        for i, w in enumerate(colw):
            gx.columns[i].width = Inches(w)
    for j, htext in enumerate(headers):
        c = gx.cell(0, j)
        c.fill.solid(); c.fill.fore_color.rgb = TEAL
        c.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = c.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.LEFT
        r = p.add_run(); r.text = htext; r.font.size = Pt(12); r.font.bold = True
        r.font.color.rgb = WHITE; r.font.name = "Segoe UI"
    for i, row in enumerate(rows, start=1):
        for j, val in enumerate(row):
            c = gx.cell(i, j)
            c.fill.solid(); c.fill.fore_color.rgb = WHITE if i % 2 else LIGHT
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = c.text_frame.paragraphs[0]
            r = p.add_run(); r.text = str(val); r.font.size = Pt(11)
            r.font.color.rgb = SLATE; r.font.name = "Segoe UI"
            if j == 0:
                r.font.bold = True
    _footer(s, _slideno[0] + 1)
    if notes:
        add_notes(s, notes)
    return s


# ===========================================================================
# THE DECK
# ===========================================================================
slide_title(
    "AI Dispatch for Telecom Field Service",
    "Go-to-Market Overview",
    "Turning messy work orders into optimal, explainable, auditable dispatch decisions — "
    "in seconds, not minutes. Prepared by Motiveminds Consulting.",
)

slide_section("The problem", "Telecom field service is expensive, manual, and breaking under volume.")

slide_bullets(
    "Why telecom field service is broken today",
    [
        "Dispatchers triage hundreds of work orders by hand, across web, IVR, email, chatbot and NOC alarms.",
        "Tickets arrive messy: missing addresses, mixed languages, every customer marks themselves 'urgent'.",
        ("Skill–job mismatch sends the wrong engineer → a wasted truck roll and a second visit.", 1),
        ("SLA breaches are discovered after the fact, not predicted.", 1),
        "When a fibre is cut, the system opens 50 tickets instead of recognising ONE outage.",
        "Every re-plan when reality breaks (a decline, an emergency) is a manual scramble.",
        "Decisions live in a dispatcher's head — not auditable, not reproducible, not defensible to a regulator.",
    ],
    kicker="Market context",
    notes="Open with the dispatcher's pain. This is the 'before' state every telecom operator recognises.",
)

slide_bullets(
    "A day in the life — the dispatcher's reality",
    [
        "08:00 — 200 tickets overnight. Three senior dispatchers start reading them one by one.",
        "09:30 — A 'P1 urgent' turns out to be a slow Wi-Fi complaint; a real fibre outage sits unnoticed in the pile.",
        "11:00 — A fibre is severed. Six alarms + a flood of calls. Each becomes its own ticket and its own truck.",
        "13:00 — A booked engineer calls in sick. The morning plan collapses; re-planning is manual and slow.",
        "17:00 — One-third of today's jobs will need a second visit. Nobody can explain why each engineer was chosen.",
        "The cost is not one big failure — it is a thousand small, invisible inefficiencies, every single day.",
    ],
    kicker="Story",
    notes="Tell this as a narrative. The audience should feel the chaos before you show the solution.",
)

slide_stats(
    "The cost of the status quo",
    [
        ("€150–600", "Typical cost of a single truck roll (industry benchmark)", ROSE),
        ("~1 in 3", "Dispatches that need a second visit", AMBER),
        ("15 min", "Average manual dispatch decision time", SLATE),
        ("82%", "Typical SLA compliance — penalties on every miss", ROSE),
        ("78%", "First-time-fix rate — the rest are repeat trucks", AMBER),
        ("Hours", "To re-plan a day after one disruption", SLATE),
    ],
    kicker="The economics",
    notes="Truck roll and second-trip economics are the headline. This is where the money is.",
)

slide_section("The solution", "FieldMind — three AI agents and one deterministic decision engine.")

slide_bullets(
    "FieldMind in one sentence",
    [
        "A field-service platform that carries every work order through Understanding → Dispatch → Reschedule,",
        ("reads messy multilingual tickets and structures them with confidence scores (Agent 1),", 1),
        ("picks the optimal technician with a transparent, scored decision (Agent 2),", 1),
        ("re-plans the day automatically when reality breaks the plan (Agent 3),", 1),
        ("and fuses a storm of alarms into ONE incident instead of fifty tickets (NOC correlation).",1),
        "Every decision is fast (sub-second), reproducible, costed, and fully auditable.",
    ],
    kicker="Value proposition",
    notes="The one-liner slide. Memorise this.",
)

slide_bullets(
    "How it works — the loop",
    [
        "Agent 1 · Understanding (Claude): raw ticket → issue type, priority + drivers, required skills, parts, "
        "network impact, SLA, and a routing decision (auto / review / triage).",
        "Agent 2 · Dispatch (solver + Claude): a hard feasibility filter eliminates ineligible engineers, then a "
        "weighted score ranks the rest; Claude explains the pick in one grounded sentence.",
        "Agent 3 · Reschedule (solver): on a decline or emergency, the same engine re-optimises the affected slice "
        "and offers genuine trade-off options.",
        "NOC correlation: co-located, co-timed alarms + tickets collapse into one major incident.",
        "Technician PWA: the engineer accepts/declines, advances status, and records the outcome — closing the loop.",
    ],
    kicker="Product",
    notes="Walk the loop. Emphasise it is ONE engine with three triggers, not three separate systems.",
)

slide_twocol(
    "The architectural moat: language vs. math",
    "Claude (LLM) — handles LANGUAGE",
    [
        "Reads messy, multilingual free text",
        "Extracts structured fields with confidence",
        "Explains a decision in plain language",
        "NEVER scores or picks the technician",
    ],
    "Solver — handles the DECISION",
    [
        "Hard constraints filter (cert / zone / shift / parts)",
        "Weighted scoring across 6 objectives",
        "Hungarian / OR-Tools assignment",
        "Sub-second, free, and 100% reproducible",
    ],
    lcolor=TEAL, rcolor=SLATE,
    kicker="Differentiation",
    notes="This is the killer slide for a technical buyer. The LLM is never in the scoring path — that is what makes "
          "decisions fast, cheap, reproducible, and auditable. A 'just put an LLM on it' competitor cannot say this.",
)

slide_bullets(
    "Explainable & auditable — by design, not by slogan",
    [
        "Because a solver computes the score, the explanation Claude writes narrates a REAL number — it cannot invent.",
        "Every agent decision logs its inputs, candidate scores, the chosen option, and the human's action.",
        ("Any assignment is replayable months later — the regulator's evidence and the engineer's debugging tool, at once.", 1),
        "Deterministic: the same inputs always produce the same decision (fixed seed). No 'why did it change?' surprises.",
        "This is the EU AI Act human-oversight story made concrete — a moat generic FSM and LLM-bolt-ons don't have.",
    ],
    kicker="Trust & compliance",
    notes="Auditability is both the regulatory moat and the debugging tool. Name the AI Act once, here.",
)

slide_section("Case study", "Fiber Outage Day — the platform under fire, end to end.")

slide_bullets(
    "Illustrative scenario: 'Fiber Outage Day' (one metro operator)",
    [
        "Morning intake — 200 mixed-channel, multilingual tickets land. Agent 1 structures them; the dispatcher "
        "trusts the green (high-confidence) ones and eyeballs the amber.",
        "A German residential ticket — 'rotes LOS-Licht, kein Internet' — becomes P1, FTTH+OTDR, parts suggested, "
        "350 customers impacted, in seconds.",
        "Dispatch — '4 of 11 eligible'. The other 7 are gone (wrong cert, zone, shift, or part). The top pick is "
        "scored and explained; confirming locks the slot so no one double-books.",
        "Midday — a fibre is cut. Six alarms fuse into ONE major incident, not six trucks.",
        "A P1 emergency lands on top — Agent 3 re-plans the affected slice and offers trade-off options; the "
        "dispatcher applies one and the board updates.",
        "An engineer declines → the job auto-reassigns to the next-best eligible engineer. No human in the loop.",
        "End of day — KPIs move, truck-roll savings are quantified, and every decision is replayable.",
    ],
    kicker="Story → product",
    notes="This is your demo, told as a story. It maps 1:1 to the live product you can show.",
)

slide_stats(
    "The outcomes (illustrative, modelled on benchmarks)",
    [
        ("82% → 95%", "SLA compliance", EMER),
        ("78% → 90%", "First-time-fix rate", EMER),
        ("15 min → 28 s", "Dispatch decision time", TEAL),
        ("1.00 → 0.82", "Travel index (−18% driving)", TEAL),
        ("50 → 1", "Tickets per mass outage", EMER),
        ("up to €34.5k", "Truck-roll cost saved / month", AMBER),
    ],
    kicker="Impact",
    notes="Be honest: these are illustrative/modelled, computed by the platform's own KPI engine on representative "
          "volumes and published industry truck-roll economics. The methodology is transparent.",
)

slide_bullets(
    "The money slide — truck-roll economics",
    [
        "A truck roll costs €150–600; roughly one in three dispatches needs a second one.",
        "FieldMind attacks both numbers at once: send the RIGHT engineer (higher first-time-fix) and send FEWER "
        "(correlation + better routing).",
        ("Model: 150 second-trips avoided / month × €230 ≈ €34,500 / month, per metro region.", 1),
        ("That compounds across regions, and before counting SLA-penalty avoidance and dispatcher time saved.", 1),
        "A field-service buyer does not remember confidence chips. They remember the number on this slide.",
    ],
    kicker="ROI",
    notes="Close the value story on money. The truck-roll number is the thing they take to their CFO.",
)

slide_table(
    "Competitive landscape",
    ["Capability", "Generic FSM (Salesforce / SAP / ServiceMax)", "'LLM bolt-on'", "FieldMind"],
    [
        ["Reads messy multilingual tickets", "Rules / manual", "Yes", "Yes (Agent 1)"],
        ["Decision is reproducible", "Partial", "No (non-deterministic)", "Yes (solver)"],
        ["Decision is explainable & audited", "Limited", "Plausible, not grounded", "Yes — grounded in real scores"],
        ["Sub-second dispatch cost", "Varies", "Slow + costly per call", "Sub-second, ~free"],
        ["Mass-outage correlation", "Add-on", "No", "Built-in"],
        ["EU AI Act / works-council ready", "Bolt-on", "No", "Designed in"],
    ],
    kicker="Positioning",
    colw=[3.0, 3.6, 2.6, 2.9],
    notes="Two competitors: incumbents (heavy, not AI-native) and LLM bolt-ons (flashy, not trustworthy). FieldMind "
          "is the trustworthy AI-native middle.",
)

slide_bullets(
    "Why now",
    [
        "AI has matured: structured extraction and multilingual reading are reliable — the language problem is solved.",
        "Regulation has arrived: the EU AI Act makes auditable, human-overseen decisions a requirement, not a nicety.",
        "Labour is scarce: senior dispatchers and certified fibre engineers are hard to hire — automation is forced, not optional.",
        "Margins are under pressure: every avoided truck roll is pure margin in a low-growth, high-capex industry.",
    ],
    kicker="Timing",
    notes="Why now = AI maturity + regulation + labour shortage + margin pressure. All four are tailwinds.",
)

slide_bullets(
    "Compliance as a sales weapon (especially in the EU/DACH)",
    [
        "Technician GPS + performance data is worker personal data — in Germany this triggers works-council "
        "co-determination on top of GDPR.",
        "Most FSM vendors treat this as an afterthought. FieldMind makes it product surface:",
        ("EU data residency; PII stripped/tokenised before the model sees anything.", 1),
        ("Human override on every automated decision, prominent in the UI.", 1),
        ("Full decision audit log — the AI Act evidence and the debugging tool in one.", 1),
        "This turns a compliance headache into a reason to buy from us.",
    ],
    kicker="Moat",
    notes="In DACH/EU this is decisive. Lead with it for German telecom buyers.",
)

slide_bullets(
    "Product surface — what users actually touch",
    [
        "Dispatcher dashboard (web): Queue, Understanding console, Dispatch console, Schedule board, Incidents, Metrics.",
        "Technician app (installable PWA): accept/decline, status stepper, parts checklist, outcome capture, optional GPS.",
        "Role-based access: dispatcher, technician, admin — each sees only what they should.",
        "Live, reproducible, and demonstrable today on a laptop — not vapourware.",
    ],
    kicker="Product",
    notes="Reassure that it is real and demonstrable. Offer the live demo here.",
)

slide_bullets(
    "Roadmap — built on the same engine",
    [
        "Predictive maintenance — pre-empt faults before the customer calls.",
        "Multi-technician crew dispatch — coordinated jobs needing several skills.",
        "Weather & traffic intelligence — proactive re-planning.",
        "Executive copilot — natural-language questions over the whole operation.",
        "Live OSS/NOC, CRM, telephony and email intake adapters.",
        "Each is ADDITIVE on the existing decision core + event substrate — not a rebuild. That is the payoff of "
        "getting the architecture right now.",
    ],
    kicker="What's next",
    notes="Roadmap = land-and-expand. Everything extends the same engine, so expansion is cheap for us and them.",
)

slide_twocol(
    "Deployment & commercial model",
    "POC (today)",
    [
        "Runs on a laptop or a single VM",
        "Synthetic data — zero compliance risk",
        "Full stack in containers, one command",
        "Fixed-fee proof of value in weeks",
    ],
    "Production (next)",
    [
        "Azure Container Apps, EU region",
        "Managed Postgres / Redis / Service Bus",
        "Real CRM / OSS-NOC / telephony intake",
        "Subscription + per-region + success fee on truck-roll savings",
    ],
    lcolor=SLATE, rcolor=TEAL,
    kicker="Commercials",
    notes="POC is low-risk and fast. Production is a managed EU deployment. Tie pricing to the savings we create.",
)

slide_bullets(
    "The ask — next steps",
    [
        "1.  Book a 30-minute live walkthrough of 'Fiber Outage Day' on real screens.",
        "2.  Pick one metro region and run a 4–6 week fixed-fee Proof of Value on your (anonymised) ticket shapes.",
        "3.  Agree the success metric up front — truck-roll savings and SLA compliance.",
        "4.  Plan the production path: EU deployment + the first live intake adapter.",
        "We bring the platform and the method; you bring one region and one success metric.",
    ],
    kicker="Call to action",
    notes="End on a concrete, low-friction ask: a demo and a scoped Proof of Value.",
)

slide_title(
    "Let's turn a thousand small inefficiencies into one measurable win.",
    "FieldMind — AI Dispatch for Telecom Field Service",
    "Motiveminds Consulting  ·  subscriptions@motiveminds.com  ·  Live demo available on request.",
)

out = os.path.join(os.path.dirname(__file__), "FieldMind_GTM_Deck.pptx")
prs.save(out)
print("Wrote", out, "—", len(prs.slides._sldIdLst), "slides")
