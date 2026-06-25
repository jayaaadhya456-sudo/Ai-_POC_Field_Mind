# FRONTEND_BUILD_GUIDE.md

**The React build: six dispatcher screens + the technician PWA.**

The backend's `/openapi.json` is the source of truth — the frontend's typed client is *generated* from it, so the UI cannot drift from the API. This guide gives you the project layout, the dependencies (and why each), the shared components, and a screen‑by‑screen build order.

---

## 1. Project layout

```
frontend/
├── package.json
├── tsconfig.json
├── vite.config.ts
├── tailwind.config.ts
├── index.html
├── public/
│   ├── manifest.json              # technician PWA manifest
│   └── icons/                     # PWA icons (192, 512)
├── src/
│   ├── main.tsx                   # React root, router, query client
│   ├── App.tsx                    # shell + route table
│   ├── lib/
│   │   ├── api.ts                 # the GENERATED typed client (see §3)
│   │   ├── auth.ts                # JWT in localStorage + axios interceptor
│   │   └── format.ts              # time/number formatting helpers (UTC ↔ local)
│   ├── tokens/
│   │   └── theme.ts               # colours for status/priority/confidence
│   ├── components/
│   │   ├── ConfidenceChip.tsx     # green / amber / red dot + %
│   │   ├── PriorityPill.tsx       # P1 red, P2 amber, P3 neutral, P4 grey
│   │   ├── SLATimer.tsx           # ticking countdown with red <60min
│   │   ├── ScoreBar.tsx           # 0..1 horizontal bar with label
│   │   ├── RoutingBadge.tsx       # auto / review / triage
│   │   ├── Sidebar.tsx
│   │   └── Toast.tsx              # for 409 / error messages
│   ├── pages/
│   │   ├── dispatcher/
│   │   │   ├── QueuePage.tsx
│   │   │   ├── UnderstandingConsolePage.tsx
│   │   │   ├── DispatchConsolePage.tsx
│   │   │   ├── ScheduleBoardPage.tsx
│   │   │   ├── IncidentsPage.tsx
│   │   │   └── MetricsPage.tsx
│   │   └── technician/
│   │       ├── HomePage.tsx
│   │       ├── JobDetailPage.tsx
│   │       └── components/
│   │           ├── JobCard.tsx
│   │           └── StatusStepper.tsx
│   └── service-worker.ts          # minimal PWA install + offline shell
└── tests/
    └── smoke.e2e.ts               # see TESTING_GUIDE §6
```

---

## 2. Dependencies and why each

| Package | Purpose | Why this one |
|---|---|---|
| `react@18`, `react-dom@18` | UI | the spec |
| `vite@5` | dev/build | fast, no config |
| `typescript@5` | types | required by the generated client |
| `tailwindcss@3` | styling | utility-first matches the wireframes |
| `react-router-dom@6` | routing | screens are 1 route each |
| `@tanstack/react-query@5` | server state | caching, refetch, optimistic updates for the assignment confirm flow |
| `axios@1` | HTTP | works with the OpenAPI generator client |
| `openapi-typescript-codegen` (devDep) | API client generation | reads `/openapi.json`, emits typed `api.ts` |
| `lucide-react` | icons | small, tree-shaken |
| `date-fns` | time formatting | UTC ↔ local without pulling Moment |
| `vite-plugin-pwa` | PWA build | service worker + manifest for the technician app |

Install:

```bash
cd frontend
npm create vite@latest . -- --template react-ts   # interactive; choose defaults
npm install react-router-dom @tanstack/react-query axios lucide-react date-fns
npm install -D tailwindcss postcss autoprefixer openapi-typescript-codegen vite-plugin-pwa
npx tailwindcss init -p
```

---

## 3. Generate the typed API client (do this every time the backend contracts change)

With the backend running locally:

```bash
npx openapi --input http://localhost:8080/openapi.json --output src/lib/generated --client axios
```

Wrapper at `src/lib/api.ts`:

```ts
import { OpenAPI } from "./generated";

OpenAPI.BASE = import.meta.env.VITE_API_BASE ?? "http://localhost:8080";
OpenAPI.TOKEN = async () => localStorage.getItem("token") ?? "";

export * from "./generated";
```

Now every page imports types and calls directly: `WorkOrdersService.createWorkOrder(...)`, `WorkOrdersService.understand(...)`, etc. **Never hand‑write request/response shapes.** When the backend adds a field, regenerate; TypeScript shows you everywhere it now matters.

---

## 4. Design tokens

`src/tokens/theme.ts`:

```ts
export const status = {
  auto:    { bg: "bg-blue-50",   text: "text-blue-700",   ring: "ring-blue-200"   },
  review:  { bg: "bg-amber-50",  text: "text-amber-800",  ring: "ring-amber-200"  },
  triage:  { bg: "bg-rose-50",   text: "text-rose-700",   ring: "ring-rose-200"   },
  ok:      { bg: "bg-emerald-50",text: "text-emerald-700",ring: "ring-emerald-200"},
  warn:    { bg: "bg-amber-50",  text: "text-amber-800",  ring: "ring-amber-200"  },
  danger:  { bg: "bg-rose-50",   text: "text-rose-700",   ring: "ring-rose-200"   },
};

export const priority = {
  P1: "bg-rose-600 text-white",
  P2: "bg-amber-500 text-white",
  P3: "bg-slate-300 text-slate-800",
  P4: "bg-slate-200 text-slate-700",
};

export const confidence = (v: number) =>
  v >= 0.9 ? "bg-emerald-500" : v >= 0.7 ? "bg-amber-500" : "bg-rose-500";
```

These map straight to the wireframe colour rules: green ≥ 90 %, amber 70–89 %, red < 70 %.

---

## 5. Shared components (build these first)

### 5.1 `ConfidenceChip`

```tsx
import { confidence } from "@/tokens/theme";

export function ConfidenceChip({ value }: { value: number }) {
  const pct = Math.round(value * 100);
  return (
    <span className="inline-flex items-center gap-1 text-xs">
      <span className={`inline-block h-2 w-2 rounded-full ${confidence(value)}`} />
      {pct}%
    </span>
  );
}
```

### 5.2 `PriorityPill`, `RoutingBadge`, `SLATimer`, `ScoreBar`

These are five‑to‑fifteen‑line components; build them as the screens need them. The pattern in §5.1 is the template — a single prop, a single visual.

### 5.3 The shell — `Sidebar.tsx` + `App.tsx`

```tsx
// App.tsx — dispatcher routes; technician redirects to /t
<Routes>
  <Route path="/login"     element={<LoginPage />} />
  <Route path="/"          element={<DispatcherShell />}>
    <Route index           element={<Navigate to="/queue" />} />
    <Route path="queue"    element={<QueuePage />} />
    <Route path="queue/:id" element={<UnderstandingConsolePage />} />
    <Route path="dispatch/:id" element={<DispatchConsolePage />} />
    <Route path="schedule" element={<ScheduleBoardPage />} />
    <Route path="incidents" element={<IncidentsPage />} />
    <Route path="metrics"  element={<MetricsPage />} />
  </Route>
  <Route path="/t"         element={<TechnicianShell />}>
    <Route index           element={<HomePage />} />
    <Route path="job/:id"  element={<JobDetailPage />} />
  </Route>
</Routes>
```

---

## 6. Screen build order (matches the dependency graph)

Build in this order so each screen can be demoed standalone before the next is done.

### 6.1 `QueuePage` — the dispatcher landing

**Binds to:** `GET /api/v1/work-orders?status=&zone=`.
**What it shows:** rows: id+age, customer/site+issue (or "awaiting understanding…"), `PriorityPill`, `RoutingBadge`, `ConfidenceChip`, `SLATimer`. Filter bar at top.
**Interaction:** click a `review`/`understood` row → `/queue/:id`.
**Done when:** the queue paints from a real seed and the filter narrows it.

### 6.2 `UnderstandingConsolePage`

**Binds to:** `POST /api/v1/work-orders/{id}/understand`.
**Layout:** two panes. Left: raw text, CRM context, 30‑day history. Right: every Agent 1 field with a `ConfidenceChip` next to it, plus the `network_impact` panel and `dispatch_readiness` strip. Buttons: **Confirm & dispatch**, **Override** (modal capturing the correction as a training signal).
**Interaction:** confirm → POST → navigate to `/dispatch/:id`.
**Done when:** confirming a German LOS ticket lands on the dispatch console.

### 6.3 `DispatchConsolePage`

**Binds to:** `POST /api/v1/work-orders/{id}/dispatch`, then `POST /api/v1/assignments`.
**Layout:** header with WO summary; feasibility line (`4 of 11 eligible`); ranked technician cards. The top card emphasised (2 px info border) with sub‑score `ScoreBar`s and the Claude `reason` text; runner‑ups as compact rows.
**Interaction:** Confirm on the top card → assignment created; show a "slot locked" toast. If 409, surface the toast "slot already taken — re‑dispatching" and re‑POST `/dispatch`.
**Done when:** ranked picks render with real sub‑scores and confirm produces a locked assignment.

### 6.4 `ScheduleBoardPage`

**Binds to:** `GET /api/v1/schedule`, `POST /api/v1/reschedule`, `POST /api/v1/reschedule/{run_id}/apply`.
**Layout:** technician‑row timeline (08:00–17:00 axis; job blocks). Disruption banner across the top when an event lands. Below the board, the three options panel as cards with travel saved, SLA improvement, confidence, narration.
**Interaction:** **Apply** on an option re‑posts; the board re‑renders.
**Done when:** an injected emergency yields three option cards and applying one re‑plans the board.

### 6.5 `IncidentsPage`

**Binds to:** `GET /api/v1/incidents`.
**What it shows:** the parent incidents from the correlation worker as cards: zone, alarm cluster size, linked ticket count, "major incident" flag. Drill‑in shows the grouped tickets.
**Done when:** the seeded 8‑alarm cluster surfaces as ONE incident.

### 6.6 `MetricsPage`

**Binds to:** `GET /api/v1/dashboard/metrics`.
**Layout:** before/after KPI tiles (SLA compliance, utilization, FTF, dispatch time, travel index, manual effort). One headline tile: **truck‑roll cost saved**. Below: recent‑decisions list linking into each audit row.
**Done when:** numbers move when you complete jobs (M3 outcomes hooks).

### 6.7 Technician PWA — `HomePage` + `JobDetailPage`

**Binds to:** `GET /api/v1/technicians/me/assignments`, `PATCH /api/v1/assignments/{id}/status`.
**Layout (mobile):** header (brand, notifications), assigned‑job card with priority pill, site, ETA, time window, required skills, parts on van (✓ if stocked). **Accept / Decline** buttons. Status stepper that maps to the state machine: Notified → Accept → En route → On site → Done.
**Interaction:** Decline opens a modal capturing reason; submit publishes a `disruption_event`. Each status button does a PATCH and advances the stepper.
**PWA bits:** `manifest.json` with name, short_name, icons, theme_color, `start_url: "/t"`, `display: "standalone"`. Service worker via `vite-plugin-pwa` with `registerType: "autoUpdate"`, network‑first for `/api/`, cache‑first for the shell.
**Done when:** you can install it to your phone home screen and decline a job that visibly fires a disruption.

---

## 7. State management pattern

For every endpoint, the page does:

```tsx
const { data, isLoading, error } = useQuery({
  queryKey: ["workOrder", id],
  queryFn: () => WorkOrdersService.get({ id }),
});
const mutation = useMutation({
  mutationFn: () => WorkOrdersService.understand({ id }),
  onSuccess: () => queryClient.invalidateQueries({ queryKey: ["workOrder", id] }),
});
```

No Redux. No bespoke store. React Query is the cache + refetch + optimistic update story for all server state. Local UI state (filter values, modal open) stays in `useState`.

---

## 8. The slot‑lock 409 dance (a small but important detail)

When the dispatcher confirms an assignment and gets a 409 ("slot taken"), the UI must:

1. Show a toast: *"That technician's slot was just taken. Re-dispatching..."*
2. Re‑POST `/work-orders/{id}/dispatch` (which excludes the now‑booked tech) — this is automatic because the backend filters by current slot occupancy.
3. Re‑render the dispatch console with the new ranking.

Done in the `onError` handler of the confirm mutation. This is the user‑facing half of bug‑prevention rule #5; without it, the dispatcher sees an error and gives up.

---

## 9. Auth (minimal for POC)

```ts
// lib/auth.ts
export async function login(email: string, password: string) {
  const res = await axios.post("/api/v1/auth/login", { email, password });
  localStorage.setItem("token", res.data.access_token);
  localStorage.setItem("role", res.data.role);
}
export const role = () => localStorage.getItem("role");
```

The router redirects technicians to `/t` and everyone else to `/queue`. JWT goes in `Authorization: Bearer` via the axios interceptor configured by the generated client. Full SSO is production work.

---

## 10. Local run

```bash
cd frontend
npm install
echo "VITE_API_BASE=http://localhost:8080" > .env.local
npm run dev
# → http://localhost:5173  (dispatcher)
# → http://localhost:5173/t (technician PWA — open on phone via local IP for the install demo)
```

In the same `package.json`:

```json
"scripts": {
  "dev": "vite",
  "build": "tsc -b && vite build",
  "preview": "vite preview",
  "gen:api": "openapi --input http://localhost:8080/openapi.json --output src/lib/generated --client axios"
}
```

`npm run gen:api` is what you run after every backend contract change.

---

## 11. Optional: Ollama for offline LLM

A backend‑side detail but worth flagging — if `LOCAL_DEV_SETUP.md §8` switches `LLM_MODE=ollama`, the frontend doesn't change at all. It still calls `/api/v1/.../understand`. The backend swaps the SDK. Add this branch in `app/services/llm.py`:

```python
if mode == "ollama":
    import httpx
    def _extract(raw, ctx):
        r = httpx.post(f"{settings.ollama_host}/api/generate",
                       json={"model": settings.ollama_model, "prompt": raw,
                             "format": "json", "stream": False}, timeout=60)
        return json.loads(r.json()["response"])
    return _extract
```

---

## 12. Exit criterion

The **Fiber Outage Day** demo (`01_POC_Feature_Development.md §2`) clicks through all six dispatcher screens and the technician PWA without dev tools open and without manual `curl` invocations. When that's true, the frontend is done.
