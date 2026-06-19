import { useEffect, useRef, useState } from "react";
import { get, post, pct, fmtTime, prioClass, prioLabel } from "../api";
import MapView from "../components/MapView.jsx";

export default function Customer() {
  const [cust, setCust] = useState(null);
  const [text, setText] = useState(
    "My internet has been down since this morning — no lights on the box, I work from home and I'm stuck.");
  const [triage, setTriage] = useState(null);
  const [track, setTrack] = useState(null);
  const [woId, setWoId] = useState(null);
  const timer = useRef(null);

  useEffect(() => {
    get("/customers?limit=1").then((d) => setCust(d.items[0]));
    return () => clearInterval(timer.current);
  }, []);

  const submit = async () => {
    if (!text.trim()) return;
    setTriage("loading");
    const res = await post("/requests", { raw_text: text, customer_id: cust?.id, location_id: cust?.location_id });
    setTriage(res.ai_triage);
    setWoId(res.work_order_id);
    startTracking(res.work_order_id);
  };

  const startTracking = (id) => {
    clearInterval(timer.current);
    const tick = async () => { try { setTrack(await get(`/work-orders/${id}/track`)); } catch {} };
    tick();
    timer.current = setInterval(tick, 4000);
  };

  const rate = async () => {
    await post(`/work-orders/${woId}/feedback`, { rating: 5, comment: "Fast and professional." });
    alert("Thanks — your 5★ rating feeds the technician's performance score.");
  };

  return (
    <div className="grid gap-3.5 h-full" style={{ gridTemplateColumns: "1fr 1fr" }}>
      <div className="panel">
        <h2 className="text-base font-semibold mb-3">Report a problem</h2>
        {cust && <div className="text-muted text-sm mb-2">Signed in as {cust.name} ({cust.vip_tier})</div>}
        <textarea className="input" rows={4} value={text} onChange={(e) => setText(e.target.value)} />
        <button className="btn mt-2.5" onClick={submit}>Submit request</button>
        {triage === "loading" && <div className="text-muted italic mt-3">AI is understanding your request…</div>}
        {triage && triage !== "loading" && (
          <div className="card mt-3.5">
            <div className="flex justify-between"><b>AI understood your issue</b>
              <span className="text-good font-bold">{pct(triage.confidence)}</span></div>
            <table className="w-full text-sm mt-1.5">
              <tbody>
                <tr><td className="text-muted py-1">Category</td><td>{triage.issue_category} / {triage.issue_subtype}</td></tr>
                <tr><td className="text-muted py-1">Priority</td><td><span className={`pill ${prioClass[triage.priority]}`}>{prioLabel(triage.priority)}</span></td></tr>
                <tr><td className="text-muted py-1">Skill</td><td>{triage.required_skills.map((s) => `${s.code} L${s.min_level}`).join(", ")}</td></tr>
                <tr><td className="text-muted py-1">Likely parts</td><td>{triage.predicted_parts.map((p) => p.sku).join(", ") || "—"}</td></tr>
                <tr><td className="text-muted py-1">Est. duration</td><td>{triage.est_duration_min} min</td></tr>
                <tr><td className="text-muted py-1">SLA due</td><td>{fmtTime(triage.sla_due_at)}</td></tr>
              </tbody>
            </table>
            {triage.clarifying_question && <div className="text-sm mt-2 text-warn">{triage.clarifying_question}</div>}
          </div>
        )}
      </div>

      <div className="panel flex flex-col">
        <h2 className="text-base font-semibold mb-3">Your service</h2>
        {!track && <div className="text-muted">Submit a request to see live tracking.</div>}
        {track && (
          <>
            <div className="card mb-3">
              <div className="flex justify-between items-center">
                <b>{track.technician ? track.technician.name : "Awaiting assignment"}</b>
                <span className={`tag ${track.status === "completed" ? "text-good" : ""}`}>{track.status}</span>
              </div>
              {track.technician && <>
                <div className="text-muted text-sm">★ {track.technician.rating} · FTFR {pct(track.technician.ftfr)}</div>
                <div className="flex justify-between text-sm mt-1.5">
                  <span>ETA <b>{fmtTime(track.eta)}</b></span>
                  <span>{track.distance_remaining_km ?? "—"} km away</span>
                </div>
              </>}
            </div>
            <div className="flex-1 min-h-[220px]">
              {track.tech_location && track.destination
                ? <MapView techs={[{ name: track.technician?.name, location: track.tech_location, load_pct: 0 }]}
                    jobs={[{ work_order_id: woId, wo_number: "You", priority: "p2_high", location: track.destination }]}
                    route={{ from: track.tech_location, to: track.destination }} />
                : <div className="text-muted text-sm">Map appears once a technician is en route.</div>}
            </div>
            <div className="flex items-center gap-2 mt-3">
              <span className="text-sm text-muted">Rate your visit:</span>
              <span className="text-warn text-2xl cursor-pointer" onClick={rate}>★★★★★</span>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
