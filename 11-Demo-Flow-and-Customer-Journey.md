# 11 · Demo Flow & Customer Journey

**Product:** FieldMind AI · **Purpose:** a scene-by-scene **live demo script** a sales engineer can run, plus the end-to-end **customer journey** it illustrates. Designed to last **12–15 minutes** and tell one continuous story.

> **The story:** *NorthStar Telecom* — a regional ISP. A residential customer's fiber goes down during a busy morning, and we watch FieldMind AI handle it end-to-end, then survive a curveball, then prove the ROI.

---

## 1. Setup (before the room)

- Open three browser windows side by side (or switch tabs): **Customer portal**, **Dispatcher dashboard**, **Technician PWA**.
- Seed: telecom vertical, ~100 techs across the metro, a live morning queue, performance scores, van stock.
- Click **"Reset demo"** to ensure a clean state.
- Have the **analytics dashboard** pre-loaded on a 4th tab.

---

## 2. The Demo, scene by scene

### Scene 1 — "The old way is broken" (1 min, narration)
Set the stage verbally: *"This is a regional ISP's dispatch desk at 9:05 AM. One dispatcher, 40 technicians, 60 open jobs, SLA clocks ticking. Today, a human decides every assignment from memory. Watch what changes when an AI dispatcher does it instead."*

### Scene 2 — Customer reports the problem (2 min) → **persona: Priya (customer)**
On the **customer portal**, type in plain language:
> *"My internet has been down since this morning — no lights on the box, I work from home and I'm stuck."*

Hit submit. Narrate what's happening live:
- The AI **understands** it (shows: category `Network outage / fiber no-signal`, confidence 91%).
- It **predicts**: skill `Fiber repair L3`, likely part `ONT-200`, est. duration `75 min`, priority `P2 High`, SLA due `2:00 PM`.
- *"No dropdowns. She described it like she'd tell a friend, and the system already knows what skill and part this needs."*

### Scene 3 — The AI dispatches in seconds (2 min) → **persona: the AI**
Switch to the **dispatcher dashboard**. The new job appears in the queue with a recommendation already attached:
- Recommended: **John D.** — confidence **93%**.
- Click the **explainability drawer**:
  > *"John was selected because he has 5 years of fiber-repair experience (level 5), is 3 km away (~9 min in current traffic), carries the ONT-200 part in his van, and has a 95% first-time-fix rate on no-signal faults."*
- Show the **alternatives**: *"Maria — 12 min further and already at 90% of her daily load. Sam — has the skill but no ONT in his van, so he'd need a depot detour (+25 min)."*
- *"This decision took under five seconds and considered skill, location, live traffic, parts, workload, and SLA simultaneously. No human can do that for 60 jobs at once."*

### Scene 4 — The human stays in control (1.5 min) → **persona: Marcus (dispatcher)**
- Demonstrate trust + control: *"Marcus doesn't have to accept it. Say a regular customer specifically asked for Sam last time."* Click **Override → Sam**, reason: *"customer continuity request."*
- Watch the board **re-optimize** the rest of the routes around the override, and note: *"That override is logged as a learning signal — next time, the system weighs continuity higher for this customer."*
- Then revert to the AI's pick (John) for the rest of the story.

### Scene 5 — Customer gets the Uber experience (1.5 min) → **persona: Priya**
Back on the **customer portal**:
- She receives: *"Your technician John is on the way — ETA 10:45 AM."* + a **live map** showing John approaching.
- *"This is the experience customers now expect from everything else in their lives. Field service finally delivers it."*

### Scene 6 — Technician shows up prepared (2 min) → **persona: Dave/John (technician)**
On the **technician PWA**:
- John's optimized day is laid out; the fiber job shows the issue, the asset's history, required skill, and **confirms the ONT is in his van**.
- He taps **En route → On site → In progress** (status flows to the customer and dashboard live).
- He uploads a **photo**, completes the **checklist**, and taps **"Draft report"** — the **AI writes the service report** from his notes/photos; he reviews and submits with a **signature**. Status → **Completed**.
- *"He spent his time fixing, not filling forms."*

### Scene 7 — The curveball: live re-optimization (2 min) → **persona: the AI + Marcus**
This is the showstopper. Fire a **scripted disruption**:
> *"A traffic accident just stalled another technician — and an emergency just came in: a hospital reports a backup-power failure."*

Watch FieldMind AI:
- Detect the stalled tech's next job is now **SLA-at-risk** → it **reassigns** that job to a nearer available tech and resequences routes.
- Classify the hospital call as **P1 critical**, **pre-empt** lower-priority work, and reroute the nearest **certified** emergency tech immediately.
- **Auto-notify** the affected lower-priority customers with new ETAs.
- *"One dispatcher just absorbed two simultaneous disruptions without touching a thing — and every affected customer already knows."*

### Scene 8 — Prove the value (1.5 min) → **persona: Elena (manager)**
Switch to the **analytics dashboard**, toggle **Before (manual) vs After (FieldMind)** on the same workload:
- Travel time **−33%**, first-time-fix **+17 pts**, SLA compliance **96%**, utilization **+15 pts**, jobs/tech/day **5.1 → 6.6**.
- Ask the **assistant**: *"Summarize this morning and tell me where we're at risk this afternoon."* — it answers in grounded plain language.
- *"That's the ROI: more jobs, fewer trucks, happier customers, with the same headcount."*

### Scene 9 — Close (30 sec)
*"From a customer typing one sentence, to an explained optimal assignment, to a live re-route under pressure, to a quantified ROI — that's FieldMind AI. The dispatcher went from doing dispatch to supervising it."*

---

## 3. Demo timing summary

| Scene | Time | Persona | Wow moment |
|-------|------|---------|-----------|
| 1 Stage-set | 1:00 | — | The problem framed |
| 2 Customer reports | 2:00 | Customer | NLU understands plain language |
| 3 AI dispatches | 2:00 | AI | <5 s explained optimal assignment |
| 4 Human control | 1:30 | Dispatcher | Override + learning |
| 5 Live tracking | 1:30 | Customer | Uber-style ETA |
| 6 Technician | 2:00 | Technician | AI-drafted report |
| 7 Re-optimization | 2:00 | AI + Dispatcher | Two disruptions absorbed live |
| 8 ROI | 1:30 | Manager | Before/after numbers |
| 9 Close | 0:30 | — | Tie it together |
| **Total** | **~14 min** | | |

---

## 4. Customer Journey Map (the experience behind the demo)

```mermaid
journey
    title Customer journey — fiber outage with FieldMind AI
    section Discover problem
      Internet goes down: 2: Customer
      Open app, describe in own words: 4: Customer
    section Get help
      AI understands + classifies instantly: 5: Customer, AI
      Optimal tech auto-assigned: 5: AI
      Receive ETA + live tracking: 5: Customer
    section Service
      Watch tech approach on map: 5: Customer
      Tech arrives prepared with right part: 5: Customer, Technician
      Fixed first time: 5: Customer, Technician
    section Close
      AI-drafted report + e-sign: 4: Technician
      Rate the service: 5: Customer
      Proactive follow-up if needed: 4: AI
```

### The same journey, "before vs after"

| Stage | Before (manual) | After (FieldMind AI) |
|-------|-----------------|----------------------|
| Report | Call center, repeat the story, rigid form | One sentence, any channel, understood instantly |
| Wait | "Sometime 8–5", no updates | Precise ETA + live tracking + proactive updates |
| Assignment | Gut-feel, maybe wrong/under-skilled tech | Optimal tech, right skill + part, explained |
| Visit | Tech may lack part → repeat visit | Arrives prepared → first-time fix |
| Disruption | Customer finds out by waiting | Auto-notified before they even notice |
| Close | Paper/manual report; no feedback loop | AI-drafted report; rating feeds learning |

---

## 5. Tips for a flawless live demo

- **Use demo mode** (cached happy-path AI responses) so a slow API never stalls the room; keep a recorded fallback video ready.
- **Narrate the constraints out loud** in Scene 3 — the "wow" is that it weighs 6+ factors at once.
- **Let the explainability drawer breathe** — pause on it; it's the trust-builder and the differentiator.
- **Save the disruption (Scene 7) as the climax** — it's the moment legacy tools visibly can't match.
- **Always end on the ROI tab** — leave the numbers on screen during Q&A.
- **Have one industry-specific variant ready** (HVAC heatwave or utility storm) if the prospect is in that vertical.

---

*Next: [12 · Metrics & KPIs →](12-Metrics-and-KPIs.md)*
