import { useEffect, useState } from "react";
import { get, post, pct } from "../api";

export default function Drawer({ woId, onChanged }) {
  const [rec, setRec] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!woId) { setRec(null); return; }
    setLoading(true); setRec(null);
    get(`/work-orders/${woId}/recommendation`)
      .then(setRec).catch((e) => setRec({ error: e.detail || String(e) }))
      .finally(() => setLoading(false));
  }, [woId]);

  if (!woId) return <div className="text-muted text-sm py-10 text-center">
    Select a job to see the AI's reasoning, the objective breakdown, the cited sources, and ranked alternatives.</div>;
  if (loading) return <div className="text-muted italic text-sm">Computing the optimal assignment…</div>;
  if (!rec || rec.error) return <div className="text-muted text-sm">{rec?.error || "No recommendation."}</div>;
  if (!rec.recommended) return <div className="text-muted text-sm">No feasible technician under the hard constraints.</div>;

  const R = rec.recommended, ob = R.objective_breakdown || {}, terms = ob.terms || {};

  const accept = async () => {
    await post(`/work-orders/${woId}/assign`, { technician_id: R.technician_id, mode: "approved" });
    onChanged && onChanged();
  };
  const override = async (techId) => {
    const reason = prompt("Override reason (logged as a learning signal):", "Customer continuity request");
    if (reason === null) return;
    await post(`/work-orders/${woId}/override`, { technician_id: techId, reason });
    onChanged && onChanged();
  };

  return (
    <div>
      <div className="card">
        <div className="flex justify-between items-center">
          <b>{R.technician_name}</b><span className="text-good font-bold">{pct(R.confidence)} confident</span>
        </div>
        <p className="text-sm leading-relaxed my-2">{R.explanation}</p>
        <div className="flex flex-wrap gap-1.5 text-xs">
          <span className="tag">🚗 {ob.travel_min} min</span>
          <span className="tag text-good">🛠 skill {pct(ob.skill_match)}</span>
          <span className="tag">⏱ slack {Math.round(ob.sla_slack_min || 0)}m</span>
          <span className="tag">📦 {ob.via_depot ? "depot detour" : "parts in van"}</span>
          <span className="tag">📊 load {pct(ob.workload_pct)}</span>
        </div>
        <div className="h3 mt-3">Objective breakdown</div>
        {Object.entries(terms).map(([k, v]) => (
          <div key={k} className="mb-1.5">
            <div className="flex justify-between text-xs text-muted"><span>{k}</span><span>{v}</span></div>
            <div className="h-2 rounded bg-panel overflow-hidden">
              <div className="h-full" style={{ width: `${Math.min(100, v * 250)}%`,
                background: "linear-gradient(90deg,#4f8cff,#7c5cff)" }} />
            </div>
          </div>
        ))}
        <button className="btn btn-sm mt-2" onClick={accept}>✓ Accept AI pick</button>
      </div>

      {R.citations?.length > 0 && <>
        <div className="h3 mt-3">Grounded in (RAG sources)</div>
        {R.citations.map((c, i) => (
          <div key={i} className="text-xs text-muted border-l-2 border-accent/50 pl-2 mb-1.5">
            <span className="tag mr-1">{c.source}</span>{c.text}
          </div>
        ))}
      </>}

      <div className="h3 mt-3">Why not someone else?</div>
      {rec.alternatives?.length === 0 && <div className="text-muted text-xs">No close alternatives.</div>}
      {rec.alternatives?.map((a) => (
        <div key={a.technician_id} className="card mb-2">
          <div className="flex justify-between text-sm"><span>#{a.rank} <b>{a.name || a.technician_id}</b></span>
            <span className="text-muted">score {a.score}</span></div>
          <div className="text-xs text-muted my-1">{a.reason_not_chosen}</div>
          <button className="btn-ghost btn-sm" onClick={() => override(a.technician_id)}>Override → this tech</button>
        </div>
      ))}
    </div>
  );
}
