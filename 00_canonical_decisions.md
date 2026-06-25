# FieldMind POC — Documentation Set

**Project:** Field Service Optimization & AI Dispatch (Telecom)
**Scope of this set:** one consolidated, locally‑runnable POC covering all three AI agents plus NOC alarm correlation, built so you can generate every byte of data on your own laptop.

---

## The two questions you asked first

**1. Can this run on a 16 GB Apple‑Silicon Mac (M‑series)?**
Yes, comfortably — *if* you keep the LLM in the cloud (Claude API) and run everything else locally. Your laptop never loads a large model; the only ML thing that lives in RAM is a ~90 MB sentence‑embedding model. A full local run (Postgres + Redis + ChromaDB + FastAPI + the React dev server + a browser) sits around **6–10 GB active**, leaving headroom. The one thing that would make it *tight* is running a local LLM (Ollama) instead of the Claude API — that's an optional offline fallback, covered in Doc 01 §6. Verdict: **green light**, with the lean‑stack guidance in Doc 01 §6 and Doc 02 §5.

**2. Does the source document cover "all the points"?**
At the **design** level — yes, every use‑case point maps to a feature. At the **build** level — no, and that gap is the honest part. Roughly:

- ✅ **Built & unit‑tested** (32 tests): the deterministic optimizer (the dispatch/reschedule brain), the inter‑agent contracts, the assignment state‑machine logic.
- 🟡 **Coded, needs local DB + an API key to actually run**: Agent 1's LLM pipeline, Agents 2/3 wiring, the API endpoints, the seed loader.
- 🟧 **Specified, not yet coded**: the 7 UI screens (frontend), the NOC alarm‑correlation worker, the real‑time event loop, end‑to‑end tests.
- 📝 **Compressed in the source, needs writing up if you want them in the deck**: the Section‑1 industry research narrative + named real‑world examples, the Section‑2 AS‑IS process breakdown, the Section‑3 TO‑BE breakdown.

The full point‑by‑point matrix is in **Doc 01 §3**.

---

## The three deliverables you asked for

| # | Your ask | Document |
|---|----------|----------|
| 1 | Detailed feature‑development document for the POC | **`01_POC_Feature_Development.md`** |
| 2 | Ideal production architecture + why it's best, with free/public components for the POC | **`02_Architecture_POC_to_Production.md`** |
| 3 | Mermaid code to run in Excalidraw — product features + user flow on each screen | **`03_Mermaid_Diagrams_for_Excalidraw.md`** |

Read them in order. Doc 01 defines *what* the POC is and what data it runs on; Doc 02 defines *how* it's wired (POC vs production); Doc 03 gives you the diagrams to drop straight into Excalidraw.

---

## One‑sentence definition of the POC

> A locally‑runnable telecom field‑service platform that carries a synthetic work order through **Understanding → Dispatch → Reschedule**, fires **NOC alarm correlation** when a mass outage lands, and shows it all through a dispatcher dashboard, a technician mobile app, a KPI view, and a decision audit — every component free/open‑source or free‑tier, every record generated on your laptop.

---

## Canonical decisions locked across all three docs

So the documents can't drift, these are fixed:

- **LLM does language, a solver does math.** Claude reads and explains; **Google OR‑Tools / SciPy** computes the actual dispatch and reschedule decisions. The LLM is never in the scoring path. This is the single most important rule in the whole design.
- **One model provider:** Claude across all three agents (`claude-sonnet-4-6` for understanding + explanations, `claude-haiku-4-5-20251001` for high‑volume classification; `claude-opus-4-8` available if a step ever needs maximum reasoning).
- **Structured JSON comes from tool use / structured outputs**, never from prefilling the assistant message.
- **Hard constraints filter first, soft objectives optimize second.** A non‑certified technician is *eliminated*, not out‑scored.
- **Agents 2 and 3 are one engine with two triggers** (a new work order vs a disruption event) and a configurable weight profile — not two scoring systems.
- **All timestamps are UTC** end to end.
- **Every agent decision is logged** (inputs, scores, the human's action) for the EU AI Act human‑oversight story.
