# DEMO_RUNBOOK.md

**The Fiber Outage Day script. ~12 minutes, repeatable, recoverable.**

This is the laminated card you read from on stage. It assumes the build is complete, the seed is loaded, and the deterministic flag is on (`OPTIMIZER_SEED=42`). Every click is listed. Every contingency is named.

---

## 1. Before the demo (T‑30 minutes)

A pre‑demo checklist that has saved more demos than anything else in this document.

### 1.1 Bring everything up

```bash
# in three terminals or via honcho
fm-reset            # drop DB, re-create, re-seed deterministically
fm-api              # API on :8080
python -m app.workers.disruption_worker
python -m app.workers.correlation_worker
cd frontend && npm run dev    # UI on :5173
```

### 1.2 Pre-flight checks

```bash
curl localhost:8080/health                  # → {"status":"ok"}
curl localhost:8080/api/v1/work-orders | head -c 200    # has rows
redis-cli ping                              # PONG
psql -U fieldmind -d fieldmind -c "SELECT count(*) FROM work_orders;"   # 200
```

### 1.3 Pre-warm Claude

The first LLM call in any process is slow (warm-up + handshake). Burn the warm-up off-stage:

```bash
curl -X POST -H "Authorization: Bearer demo" \
  localhost:8080/api/v1/work-orders/{any-id}/understand
```

### 1.4 Pre-open the browser tabs

In the order you'll need them — not switching tabs is the difference between a 12-minute and a 18-minute demo:

| Tab | URL | Reason |
|---|---|---|
| 1 | `http://localhost:5173/queue` | landing screen |
| 2 | `http://localhost:5173/queue/{pre-chosen-wo-id}` | the German LOS ticket |
| 3 | `http://localhost:5173/schedule` | for the reschedule act |
| 4 | `http://localhost:5173/incidents` | for the mass-outage act |
| 5 | `http://localhost:5173/metrics` | the close |
| 6 | `http://localhost:5173/t` | technician PWA (separate window, narrow it to phone width) |

### 1.5 Pick your demo work order

The seed produces a stable WO id for the demo flagship — the German residential LOS ticket. Note it down (`{DEMO_WO_ID}`) for tab 2. The deterministic seed means this id is the same every run.

### 1.6 The minimum requirements for "ready"

- All five services up.
- 32 unit tests green (`fm-test`).
- The flagship WO opens cleanly in tab 2.
- The PWA installs to your phone via the local IP (you'll show this).
- An internet connection (Claude API). **Fallback plan:** set `LLM_MODE=stub` in `.env` and restart the API — the demo still works with canned LLM responses.

---

## 2. The script — 12 minutes, 9 beats

Each beat: what you say (T), what you do (D), what to look at (L), how long (~).

### Beat 1 — Set the scene (~45 s)

**T:** "A telecom operator running fiber, enterprise MPLS, and mobile towers across one metro. Today, the dispatcher gets ~200 tickets across web, email, IVR, NOC alarms. Right now, three senior dispatchers triage them by hand. We're going to watch one working day."

**D:** Tab 1 — show the queue. ~200 rows, mixed languages, mixed channels.

**L:** the variety. Point at the green/amber/red confidence chips on the right.

### Beat 2 — Agent 1 understanding (~90 s)

**T:** "Step one: read the ticket. This one's German, from a residential customer. Just a sentence. The system reads it in any language and turns it into a structured work order."

**D:** Click the flagship row → tab 2 opens the Understanding console.

**L:** Talk through the right pane *in this order*:
1. Issue type (`Connectivity – FTTH LOS Fault`), green chip.
2. Three ranked root causes with confidences.
3. Priority P1 — point at the **drivers**: "full_outage, repeat_fault_30d, residential". "It's not P1 because the user typed urgent — it's P1 because there's a real outage and we saw this customer 12 days ago. The driver list is the audit trail."
4. SLA target: 240 / 1440 minutes. "This comes from the policy table, not the model — the LLM cannot set a contractual SLA."
5. Required skills: FTTH_CERTIFIED, OTDR.
6. **Network impact:** "350 customers affected, 12 of them enterprise, backhaul flag. This is what tells the dispatcher to take it seriously *before* a manager calls."
7. **Dispatch readiness 0.86, no blockers.** "Green light to assign."

**D:** Click **Confirm & dispatch**.

### Beat 3 — Agent 2 dispatch (~90 s)

**T:** "Now the AI picks the technician. *And* — here's the architectural point — the AI doesn't pick. A solver picks. The AI explains."

**D:** Tab now shows the Dispatch console.

**L:** Talk through *in this order*:
1. "Feasibility: 4 of 11 eligible. The other 7 are gone — not down-ranked, gone. Wrong cert, wrong zone, wrong shift, or no part on the van."
2. Top recommendation card. Walk the sub-score bars: travel 0.91, SLA-risk 0.88, criticality 1.0 (banking customer in this run), workload 0.74, **fibre FTF 0.95**, proficiency 0.80.
3. Read the Claude **reason** aloud. "This is a one-line explanation, but every number it cites is a real computed score. We're not inventing reasons."

**D:** Click **Confirm**. A toast says *"Slot locked."*

**T:** "If a second dispatcher tries to book that same slot, the system rejects it — Postgres unique constraint plus a Redis lock. Two dispatchers can't fight."

### Beat 4 — The technician responds (~45 s)

**D:** Switch to the PWA window (tab 6).

**L:** "On the technician's phone. Notification, job card, parts on the van (✓ stocked), Accept / Decline."

**D:** Click **Accept** → status stepper advances to *Notified → Accepted*.

**T:** "If they'd declined — and we'll see that later — that fires a disruption event and Agent 3 kicks in automatically."

### Beat 5 — Mass outage drops (~90 s)

**T:** "Mid-morning. Someone's just severed a fibre. Six alarms in 90 seconds, all from the same zone, plus a flood of customer complaints. The traditional system opens six tickets. Look what this one does."

**D:** Trigger the alarm cluster:

```bash
curl -X POST -H "Authorization: Bearer demo" \
  localhost:8080/api/v1/demo/inject-mass-outage
```

(The demo controller endpoint is in `main.py` behind `if settings.demo_mode: ...`.)

Wait 5–10 s for the correlation worker to fire.

**D:** Tab 4 — Incidents.

**L:** "One incident, not six. Six alarms grouped under one parent. Major incident flag, alarm count, linked tickets. The dispatcher sees the *outage*, not the tickets."

### Beat 6 — Agent 3 reschedule (~120 s)

**T:** "And now a P1 banking emergency lands on top. The morning plan is dead. Agent 3 doesn't ask anyone — it re-plans the affected slice in three ways and shows you the trade-offs."

**D:** Inject:

```bash
curl -X POST -H "Authorization: Bearer demo" \
  localhost:8080/api/v1/demo/inject-emergency
```

**D:** Tab 3 — Schedule board. A disruption banner is at the top.

**L:** Three option cards appear under the board:
1. **Minimize SLA risk** (recommended) — 3 jobs moved, +12 min travel, saves the breach.
2. **Minimize travel** — 2 jobs moved, saves 28 min travel, 1 SLA at risk.
3. **Balanced**.

**T:** "These aren't cosmetic — they're three real solver runs under different weights. Look at the numbers; they're different plans."

**D:** Click **Apply** on option 1. The board re-renders.

### Beat 7 — Decline cascade (~45 s)

**T:** "And reality keeps moving. One of the techs we just reassigned says no."

**D:** Switch to PWA tab. On the displaced job, click **Decline → reason: vehicle issue**.

**L:** Watch the schedule board (tab 3) re-shuffle within a few seconds. "Decline → disruption event → Agent 3 fires again → board updates. No human in this loop."

### Beat 8 — End of day metrics (~75 s)

**D:** Tab 5 — Metrics.

**L:** Talk through:
1. Before/after KPIs: SLA compliance 82 → 95%, FTF 78 → 90%, dispatch time 15 min → 28 s.
2. The headline tile: **truck-roll cost saved — €34,500 / month**. "Industry's truck roll is €150–€600 typical; one-third of dispatches need a second trip; this attacks both."
3. Decision audit list. Click the morning's flagship assignment.

**L:** The audit replay: inputs Agent 2 saw, all six sub-scores, the chosen technician, who confirmed it.

**T:** "Every automated decision is replayable. That's the EU AI Act story — and it's the thing that lets us debug a dispatch six months from now."

### Beat 9 — Close (~30 s)

**T:** "Three agents, one engine, on synthetic data, on a laptop. Production swaps three components — durable bus, managed Postgres/Redis, real Maps — and adds real OSS feeds. The architecture doesn't move."

End on the metrics tab.

---

## 3. Contingency table

Every demo failure I've seen on a system like this is in here.

| Symptom | Cause | What to do live |
|---|---|---|
| `/understand` is slow (>10 s) | first LLM call of the session | run the pre‑warm in §1.3 *before* anyone is in the room |
| `/understand` returns 422 | LLM produced malformed JSON (rare) | rerun once; if it persists, switch `LLM_MODE=stub` and restart API. Audience won't notice — the stub returns the canned demo extraction |
| `/dispatch` returns empty | feasibility filter eliminated everyone — likely a stale Postgres state | run `fm-reset`. This is why a clean reset is part of pre‑flight |
| 409 on Confirm | someone else (or a previous demo) booked the slot | click Confirm again — the UI re‑dispatches automatically. Don't apologise, it's the slot‑lock feature working |
| Incidents view empty after mass‑outage inject | correlation worker isn't running | check terminal 4. The worker scans every 30 s — wait one more cycle |
| PWA won't install on phone | local IP issue | open the phone browser to `http://<your-mac-ip>:5173/t` while on the same Wi‑Fi. Have the IP ready in §1 |
| Reschedule options identical | the three weight profiles all picked the same plan (happens on small affected slices) | accept it: tell the audience "the three trade‑offs collapsed to one plan — that's the algorithm telling you there's no real choice here, which is itself useful" |
| Audit replay missing scores | older assignment from a prior run | use the morning flagship — its audit row was written this session |
| Browser tab on the wrong screen at the wrong moment | tab discipline failure | rehearse the tab order at least twice the night before |
| Internet drops | Claude API unreachable | switch `LLM_MODE=stub` in `.env`, `kill -HUP` the uvicorn worker. Stub returns the canned extraction; demo continues |

---

## 4. The demo controller endpoints

Two endpoints exist *only* in demo mode (`settings.demo_mode = true`):

| Endpoint | Effect |
|---|---|
| `POST /api/v1/demo/inject-mass-outage` | inserts ~6 co‑located alarms in zone DE‑MUC‑01 over a 90‑second window |
| `POST /api/v1/demo/inject-emergency` | inserts a P1 banking work order in DE‑MUC‑01 with restore_deadline=120 min and publishes the disruption |

Both are idempotent within a 5‑minute window so accidental double‑clicks don't double‑seed.

---

## 5. The talk‑track principles (when you go off script)

1. **Lead with the architectural point, then the feature.** Every screen demos one principle — the dispatch console is "LLM explains, solver decides," not "look at this nice ranking."
2. **Name the regulatory moat once.** When the audit panel comes up: "this is the EU AI Act human-oversight evidence." Don't repeat it.
3. **Don't apologise for what the POC isn't.** Predictive maintenance, copilot, multi-crew: "named roadmap, deliberately not in this build."
4. **Truck-roll cost saved is the close.** A field-service buyer doesn't remember confidence chips; they remember €34,500/month.
5. **If something breaks, stay in character.** "Funny you should ask — this is exactly the kind of disruption Agent 3 was built for." Then move on.

---

## 6. After the demo

```bash
# stop everything
pkill -f uvicorn
pkill -f disruption_worker
pkill -f correlation_worker

# leave the seed in place if you want to demo again in 10 minutes
# else fm-reset to a clean state
```

Keep a recording. The recording is the asset, and it's also the runbook for the engineer who joins next month.
