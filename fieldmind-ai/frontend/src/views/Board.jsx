import { useCallback, useEffect, useState } from "react";
import { get, post, pct, prioClass, prioLabel } from "../api";
import MapView from "../components/MapView.jsx";
import Drawer from "../components/Drawer.jsx";

export default function Board({ bump }) {
  const [queue, setQueue] = useState([]);
  const [techs, setTechs] = useState([]);
  const [selected, setSelected] = useState(null);
  const [risks, setRisks] = useState([]);
  const [q, setQ] = useState("");
  const [answer, setAnswer] = useState("");

  const load = useCallback(async () => {
    const [qd, td, sd] = await Promise.all([
      get("/dispatch/queue"), get("/technicians"), get("/dispatch/sla-risks")]);
    setQueue(qd.items); setTechs(td.items); setRisks(sd.items);
  }, []);
  useEffect(() => { load(); }, [load, bump]);

  const ask = async () => {
    if (!q.trim()) return;
    setAnswer("Thinking…");
    const r = await post("/assistant/query", { query: q });
    setAnswer(r.answer);
  };

  return (
    <div className="grid gap-3.5 h-full" style={{ gridTemplateColumns: "360px 1fr 360px" }}>
      <div className="panel">
        <div className="h3">Assignment queue ({queue.length})</div>
        {queue.length === 0 && <div className="text-muted text-sm">Queue empty — submit a request or reset.</div>}
        {queue.map((i) => (
          <div key={i.work_order_id} onClick={() => setSelected(i.work_order_id)}
            className={`card mb-2.5 cursor-pointer hover:border-accent ${selected === i.work_order_id ? "border-accent ring-1 ring-accent" : ""}`}>
            <div className="flex justify-between items-center">
              <span className="font-bold">{i.wo_number}</span>
              <span className={`pill ${prioClass[i.priority]}`}>{prioLabel(i.priority)}</span>
            </div>
            <div className="text-sm my-1">{i.issue_category} / {i.issue_subtype}
              {i.is_warranty && <span className="tag text-good ml-1">warranty</span>}
              {i.repeat_failure && <span className="tag text-bad ml-1">repeat-failure</span>}</div>
            <div className="text-muted text-xs">{i.customer?.name} · {i.location?.zone} · SLA{" "}
              <span style={{ color: i.sla_risk >= 0.6 ? "#ff5d6c" : i.sla_risk >= 0.35 ? "#ffb020" : "#28c98b" }}>
                {Math.round(i.sla_risk * 100)}% risk</span></div>
            {i.recommendation ? (
              <div className="mt-2 pt-2 border-t border-dashed border-line flex justify-between text-sm">
                <span>AI: <b>{i.recommendation.technician_name}</b></span>
                <span className="text-good font-bold">{pct(i.recommendation.confidence)}</span>
              </div>
            ) : <div className="mt-2 text-bad text-xs">No feasible technician</div>}
          </div>
        ))}
      </div>

      <div className="panel p-2 relative">
        <MapView techs={techs} jobs={queue} selectedId={selected} />
        <div className="absolute bottom-5 left-5 text-[11px] text-muted bg-ink/70 px-2.5 py-1.5 rounded-lg border border-line">
          ● technician &nbsp; ◆ open job &nbsp; ◆ selected (amber)
        </div>
      </div>

      <div className="panel">
        <div className="h3">Explainability — “Why this technician?”</div>
        <Drawer woId={selected} onChanged={() => { setSelected(null); load(); }} />

        <div className="h3 mt-4">SLA risk</div>
        {risks.length === 0 && <div className="text-muted text-sm">No jobs at SLA risk.</div>}
        {risks.slice(0, 6).map((r) => (
          <div key={r.work_order_id} className="flex justify-between text-sm py-1 border-b border-line">
            <span>{r.wo_number} <span className={`pill ${prioClass[r.priority]}`}>{prioLabel(r.priority)}</span></span>
            <span className="text-bad">{Math.round(r.sla_risk * 100)}%</span>
          </div>
        ))}

        <div className="h3 mt-4">Dispatch copilot</div>
        <input className="input" placeholder="Which jobs are at SLA risk this afternoon?"
          value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => e.key === "Enter" && ask()} />
        <button className="btn btn-sm mt-2" onClick={ask}>Ask</button>
        {answer && <div className="text-sm mt-2 whitespace-pre-wrap">{answer}</div>}
      </div>
    </div>
  );
}
