import { useState } from "react";
import { post, fmtTime } from "../api";

export default function Demo({ state, events, reset, refresh }) {
  const [result, setResult] = useState("");

  const disrupt = async (type) => {
    setResult("Firing disruption…");
    const body = { type };
    if (type === "traffic_incident") body.region = "south";
    if (type === "emergency") {
      const t = prompt("Emergency description:", "Hospital ICU backup power unit is failing intermittently.");
      if (t === null) { setResult(""); return; }
      body.raw_text = t;
    }
    const res = await post("/demo/disruption", body);
    setResult(JSON.stringify(res, null, 2).slice(0, 1400));
    refresh && refresh();
  };

  return (
    <div className="grid gap-3.5 h-full" style={{ gridTemplateColumns: "1fr 1fr" }}>
      <div className="panel">
        <h2 className="text-base font-semibold mb-3">Scripted disruptions (Scene 7)</h2>
        <div className="flex flex-wrap gap-2">
          <button className="btn bg-bad" onClick={() => disrupt("emergency")}>🚨 Emergency (P1)</button>
          <button className="btn bg-warn text-black" onClick={() => disrupt("traffic_incident")}>🚦 Traffic incident</button>
          <button className="btn bg-warn text-black" onClick={() => disrupt("sick_leave")}>🤒 Sick leave</button>
          <button className="btn-ghost" onClick={() => disrupt("reschedule")}>📅 Reschedule</button>
        </div>
        {result && <pre className="text-xs mt-3 whitespace-pre-wrap text-muted">{result}</pre>}

        <h2 className="text-base font-semibold mt-5 mb-2">Vertical pack</h2>
        <div className="flex gap-2">
          {["telecom", "hvac", "utilities"].map((v) => (
            <button key={v} className="btn-ghost btn-sm" onClick={() => reset(v)}>{v}</button>
          ))}
        </div>
        {state && <div className="text-muted text-sm mt-3">
          Techs {state.counts.technicians} · Customers {state.counts.customers} · Open {state.counts.open} ·
          Assigned {state.counts.assigned} · In-progress {state.counts.in_progress} · Completed {state.counts.completed}
          <div className="mt-1">Traffic global ×{state.traffic.global}
            {Object.keys(state.traffic.zones).length > 0 && ` · zones ${JSON.stringify(state.traffic.zones)}`}</div>
        </div>}
      </div>

      <div className="panel">
        <div className="h3">Live event stream (WebSocket)</div>
        <div className="font-mono text-xs">
          {events.length === 0 && <div className="text-muted">Waiting for events…</div>}
          {events.map((e, i) => (
            <div key={i} className="py-1 border-b border-line">
              <span className="text-muted">{fmtTime(e.time)}</span>{" "}
              <span className="text-accent">{e.channel}</span> <b>{e.type}</b>{" "}
              <span className="text-muted">{JSON.stringify(e.data).slice(0, 90)}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
