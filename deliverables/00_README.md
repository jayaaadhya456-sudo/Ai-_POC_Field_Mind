# FieldMind AI — Deliverables (Markdown)

Prepared by **Motiveminds Consulting Pvt. Ltd.** · Solution: **FieldMind AI** · Version: **POC**

This folder contains the markdown deliverables for FieldMind AI, tuned for two prospects —
**Vena Group** (renewable energy O&M) and **Alghanim** (facilities management) — and generated
from the actual POC source code in this repository plus the two client proposals.

| # | Document | Purpose | Audience |
|---|---|---|---|
| 01 | [Concept Document](01_Concept_Document.md) | What FieldMind is, the problem it solves, the AI agents, and why it fits both clients | Sponsors, product, evaluators |
| 02 | [Architecture Document](02_Architecture_Document.md) | System design, components, data model, domain-pack mechanism, production roadmap | CTO, architects, engineering |
| 03 | [POC Package Document](03_POC_Package.md) | What's built & verified, how to run, demo runbook, scope & acceptance | Delivery, technical buyers |
| 04 | [GTM Deck](04_GTM_Deck.md) | Go-to-market presentation (Marp-ready slides) with both case studies | Sales / GTM / leadership |
| 05 | [Case Study — Vena](05_CaseStudy_Vena.md) | Renewable-energy story, before/after, numbers | GTM, Vena stakeholders |
| 06 | [Case Study — Alghanim](06_CaseStudy_Alghanim.md) | Facilities-management story, before/after, numbers | GTM, Alghanim stakeholders |

## How to produce the PPT from the deck
`04_GTM_Deck.md` is written for **[Marp](https://marp.app/)**. To export a `.pptx`:
```bash
npx @marp-team/marp-cli@latest deliverables/04_GTM_Deck.md -o FieldMind_GTM.pptx
```
(or open it in the Marp VS Code extension → Export → PowerPoint).

## Source of truth
Everything here is grounded in:
- the running POC in this repo (`backend/`, `frontend/`, `docker-compose.yml`);
- the **domain packs** (`backend/app/domains/{telecom,renewable,facilities}.py`);
- the two client proposals (*FieldMind AI Proposal* — Alghanim; *FieldMind AI Renewable Energy* — Vena).

> Honesty note carried throughout: where the POC uses deterministic stand-ins for the
> production LLM, this is stated explicitly. The decision engine (SLA, eligibility,
> scoring, audit) is real and production-grade today.
