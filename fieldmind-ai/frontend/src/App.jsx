import { useCallback, useEffect, useState } from "react";
import { get, post } from "./api";
import { useWS } from "./useWS";
import Board from "./views/Board.jsx";
import Schedule from "./views/Schedule.jsx";
import Customer from "./views/Customer.jsx";
import Technician from "./views/Technician.jsx";
import Analytics from "./views/Analytics.jsx";
import Notifications from "./views/Notifications.jsx";
import Demo from "./views/Demo.jsx";

const TABS = [
  ["board", "Dispatcher Board"],
  ["schedule", "Schedule"],
  ["customer", "Customer Portal"],
  ["tech", "Technician PWA"],
  ["analytics", "Analytics / ROI"],
  ["notifications", "Notifications"],
  ["demo", "Demo Control"],
];

function Badge({ on, children }) {
  return <span className={`text-[11px] px-2.5 py-1 rounded-full border whitespace-nowrap ${
    on === true ? "text-good border-good/40" : on === false ? "text-muted border-line" : "text-muted border-line"
  }`}>{children}</span>;
}

export default function App() {
  const [tab, setTab] = useState("board");
  const [state, setState] = useState(null);
  const [models, setModels] = useState(null);
  const [bump, setBump] = useState(0);

  const onEvent = useCallback((evt) => {
    if (["work_order.assigned", "assignment.overridden", "dispatch.reoptimized", "work_order.created",
         "demo.reset", "work_order.status_changed", "recommendation.ready", "emergency.created"].includes(evt.type))
      setBump((b) => b + 1);
  }, []);
  const { status, events } = useWS(onEvent);

  const refreshState = useCallback(async () => {
    setState(await get("/demo/state"));
    setModels(await get("/models"));
  }, []);
  useEffect(() => { refreshState(); }, [refreshState, bump]);

  const reset = async (vertical) => {
    await post("/demo/reset" + (vertical ? `?vertical=${vertical}` : ""));
    setBump((b) => b + 1);
  };

  return (
    <div className="h-full flex flex-col overflow-hidden">
      <header className="flex items-center gap-3 px-4 py-2.5 border-b border-line bg-ink/80 backdrop-blur">
        <div className="font-bold text-lg">Field<span className="text-accent">Mind</span> AI</div>
        {state && <>
          <Badge>{state.vertical}</Badge>
          <Badge on={state.agent_mode === "llm"}>agent: {state.agent_mode}</Badge>
          <Badge on={state.integrations.llm}>{state.integrations.llm ? "LLM ✓" : "LLM heuristic"}</Badge>
          <Badge on={state.integrations.maps}>{state.integrations.maps ? "Maps ✓" : "Maps estimate"}</Badge>
          {models && <Badge>solver: {models.solver}</Badge>}
          {models && <Badge>RAG: {models.rag}</Badge>}
        </>}
        <div className="flex-1" />
        <Badge on={status === "live"}>{status === "live" ? "● live" : "○ " + status}</Badge>
        <button className="btn-ghost btn-sm" onClick={() => reset()}>↺ Reset demo</button>
      </header>

      <nav className="flex gap-1 px-4 pt-2 bg-ink/50">
        {TABS.map(([k, label]) => (
          <div key={k} onClick={() => setTab(k)}
            className={`px-4 py-2 cursor-pointer font-semibold text-sm rounded-t-lg border ${
              tab === k ? "text-white bg-panel border-line border-b-panel" : "text-muted border-transparent"
            }`}>{label}</div>
        ))}
      </nav>

      <main className="flex-1 overflow-hidden p-3.5">
        {tab === "board" && <Board bump={bump} />}
        {tab === "schedule" && <Schedule bump={bump} />}
        {tab === "customer" && <Customer />}
        {tab === "tech" && <Technician />}
        {tab === "analytics" && <Analytics bump={bump} />}
        {tab === "notifications" && <Notifications bump={bump} events={events} />}
        {tab === "demo" && <Demo state={state} events={events} reset={reset} refresh={refreshState} />}
      </main>
    </div>
  );
}
