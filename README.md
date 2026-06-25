# FieldMind — AI Build Workspace

**This workspace is set up for vibe coding (Cursor, Claude Code, Continue, GitHub Copilot Chat). It contains the curated documentation an AI assistant needs to build the FieldMind POC end to end.**

---

## What's in this folder

```
fieldmind_workspace/
├── .cursorrules                         ← THE rules file. Read it first.
├── README.md                            ← this file
└── docs/
    ├── always-loaded/                   ← pin these 8 to your AI's context
    │   ├── 00_canonical_decisions.md
    │   ├── 01_poc_feature_dev.md
    │   ├── 02_architecture.md
    │   ├── 03_data_model.md
    │   ├── 04_api_spec.md
    │   ├── 05_ai_optimization.md
    │   ├── BUILD_PLAN.md
    │   └── LOCAL_DEV_SETUP.md
    ├── task-scoped/                     ← pin ONE at a time, when you need it
    │   ├── workers_build.md             ← when building Agent 3 / alarm correlation
    │   ├── frontend_build.md            ← when building the React UI / PWA
    │   ├── testing.md                   ← when writing tests
    │   └── demo_runbook.md              ← when preparing the demo
    └── reference/                       ← on disk, never pinned, opened on demand
        ├── ui_ux_spec.md                ← screen specs / wireframes
        ├── implementation_guide.md      ← phased build & bug-prevention rules
        ├── poc_scope_test_plan.md       ← acceptance criteria
        ├── setup_runbook.md             ← Docker Compose alternative to native install
        ├── roadmap.md                   ← what's deliberately deferred
        └── mermaid_diagrams.md          ← architecture + flows + ER diagram
```

---

## How to use this with your AI tool

### Cursor

1. Open this folder in Cursor (`File → Open Folder…`).
2. Cursor auto-loads `.cursorrules` — you don't have to do anything.
3. At the start of each chat, type:
   ```
   @docs/always-loaded
   ```
   and Cursor will index every file in that folder.
4. When you start working on a specific area, add the task-scoped doc:
   ```
   @docs/task-scoped/workers_build.md   build the disruption worker per M4
   ```
5. Remove the task-scoped doc when you move on to a different area. Don't pin all four at once.

### Claude Code

1. Rename `.cursorrules` to `CLAUDE.md`:
   ```bash
   cd fieldmind_workspace && mv .cursorrules CLAUDE.md
   ```
   Claude Code reads `CLAUDE.md` automatically at session start.
2. At the start of each session, run:
   ```
   /add docs/always-loaded/*.md
   ```
3. Add a task-scoped doc when relevant:
   ```
   /add docs/task-scoped/frontend_build.md
   ```

### Continue (VS Code)

1. Create `.continuerc.json`:
   ```json
   { "systemMessage": "See .cursorrules in repo root", "contextProviders": [{"name": "folder", "params": {"folders": ["docs/always-loaded"]}}] }
   ```
   Or just use `@folder docs/always-loaded` at the start of each chat.

### GitHub Copilot Chat

Copilot Chat doesn't honour `.cursorrules` directly, but you can paste the contents of `.cursorrules` into a saved "Personal instructions" block in Copilot settings. Then `@workspace` references the docs.

---

## Recommended first session

In your AI chat, paste this verbatim and let it lead the next 30 minutes:

```
Read .cursorrules. Read every file in docs/always-loaded/. Confirm:
  1. You understand the LLM-vs-solver split and the 12 architectural rules.
  2. You know the current build status (32 unit tests green; the workers and
     frontend are 🟧 not yet built).
  3. You can name the eight milestones in BUILD_PLAN.md and tell me which is next.
Then walk me through LOCAL_DEV_SETUP.md and verify my environment is ready.
```

After that runs cleanly, you're ready to start building. The next prompt should be `BUILD_PLAN.md M0` — get Postgres + Redis + migrations + seed working — and proceed milestone by milestone.

---

## Honest scope of this workspace

This workspace contains **18 markdown files**, deliberately. Not 30, not 50. The discipline:

- **8 always-loaded** are the irreducible context the AI needs at all times.
- **4 task-scoped** are the deep dives that bloat context if pinned permanently.
- **6 reference** are useful for humans but rarely needed by the AI day-to-day.

If you pin everything, the AI's attention gets diluted across redundant docs and it starts contradicting itself. Use the structure.

If you find a real documentation gap during the build that none of these 18 covers, write a 19th doc. But don't write a 19th doc just for symmetry — every doc is overhead.

---

## The companion code package

The verified backend code (32 passing tests) lives outside this workspace at `fieldmind_poc_repo/`. To build end-to-end:

```bash
# get the code (from your fieldmind_poc_repo/ folder)
cp -r /path/to/fieldmind_poc_repo backend
cp -r /path/to/fieldmind_poc_repo/docker-compose.yml .

# you'll create the frontend during M6
mkdir frontend

# verify the backend before adding your AI in the loop
cd backend && python3.11 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python -m pytest tests/ -q     # → 32 passed
```

Now point your AI at the workspace + the code and start at M0 of `BUILD_PLAN.md`.

---

## When you're done

The POC is built end-to-end when:

- All 8 milestones in `BUILD_PLAN.md` are ticked.
- `pytest` shows all five test layers green (`testing.md`).
- The `Fiber Outage Day` script from `demo_runbook.md` runs twice cleanly with no manual intervention.

That's the build.
