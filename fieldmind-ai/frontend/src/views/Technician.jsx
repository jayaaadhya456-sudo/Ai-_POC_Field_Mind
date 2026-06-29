import { useEffect, useState } from "react";
import { api, get, post, prioClass, prioLabel } from "../api";

const NEXT = { assigned: "accepted", accepted: "en_route", en_route: "on_site",
  on_site: "in_progress", in_progress: "completed", paused: "in_progress" };

export default function Technician() {
  const [techs, setTechs] = useState([]);
  const [techId, setTechId] = useState("");
  const [jobs, setJobs] = useState([]);
  const [reports, setReports] = useState({});
  const [atts, setAtts] = useState({});

  useEffect(() => {
    get("/technicians").then((d) => {
      const sorted = d.items.sort((a, b) => a.name.localeCompare(b.name));
      setTechs(sorted);
      if (sorted[0]) setTechId(sorted[0].technician_id);
    });
  }, []);
  useEffect(() => { if (techId) loadJobs(); }, [techId]);

  const loadJobs = async () => {
    const d = await get(`/technicians/me/jobs?technician_id=${techId}`);
    setJobs(d.jobs);
    const a = {};
    for (const j of d.jobs) a[j.work_order_id] = (await get(`/work-orders/${j.work_order_id}/attachments`)).items;
    setAtts(a);
  };
  const status = async (woId, st) => {
    try { await post(`/work-orders/${woId}/status`, { status: st }); } catch (e) { alert(e.detail || e); return; }
    loadJobs();
  };
  const draft = async (woId) => {
    setReports((r) => ({ ...r, [woId]: "loading" }));
    const res = await post(`/work-orders/${woId}/report`, {
      ai_assist: true, notes: "Diagnosed and resolved on site; verified operation with the customer.",
      parts_used: [], checklist: [{ item: "Operation verified", result: "pass" }],
      signature_data_url: "data:image/png;base64,iVBORw0KGgo=" });
    setReports((r) => ({ ...r, [woId]: res.work_performed }));
  };
  const upload = async (woId, file) => {
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    fd.append("kind", "photo");
    await api(`/work-orders/${woId}/attachments`, { method: "POST", form: fd });
    setAtts((a) => ({ ...a, [woId]: (a[woId] || []).concat({ url: URL.createObjectURL(file), kind: "photo" }) }));
  };

  return (
    <div className="grid gap-3.5 h-full" style={{ gridTemplateColumns: "280px 1fr" }}>
      <div className="panel">
        <div className="h3">Technician</div>
        <select className="input" value={techId} onChange={(e) => setTechId(e.target.value)}>
          {techs.map((t) => <option key={t.technician_id} value={t.technician_id}>{t.name} — {t.zone}</option>)}
        </select>
        <div className="text-muted text-sm mt-2.5">{jobs.length} job(s) today</div>
      </div>
      <div className="panel">
        <h2 className="text-base font-semibold mb-3">My optimized day</h2>
        {jobs.length === 0 && <div className="text-muted">No assigned jobs. Accept a recommendation on the Board.</div>}
        {jobs.map((j) => {
          const next = NEXT[j.status];
          return (
            <div key={j.work_order_id} className="card mb-2.5">
              <div className="flex justify-between items-center">
                <span className="font-bold">{j.wo_number}</span>
                <span className={`pill ${prioClass[j.priority]}`}>{prioLabel(j.priority)}</span>
              </div>
              <div className="text-sm my-1">{j.issue} · {j.customer}</div>
              <div className="text-muted text-xs">{j.address} · {j.est_duration_min} min · status <b>{j.status}</b></div>
              <div className="text-xs my-1.5">Parts: {(j.required_parts || []).map((p) =>
                <span key={p.sku} className={`tag mr-1 ${p.in_van ? "text-good" : "text-bad"}`}>{p.sku} {p.in_van ? "✓ van" : "✗"}</span>) || "—"}</div>
              <div className="flex flex-wrap gap-2 mt-1.5 items-center">
                {next && <button className="btn btn-sm" onClick={() => status(j.work_order_id, next)}>{next.replace("_", " ")}</button>}
                <button className="btn-ghost btn-sm" onClick={() => draft(j.work_order_id)}>📝 AI report</button>
                {j.nav_url && <a href={j.nav_url} target="_blank" rel="noreferrer"><button className="btn-ghost btn-sm">🧭 Navigate</button></a>}
                <label className="btn-ghost btn-sm cursor-pointer">📷 Photo
                  <input type="file" accept="image/*" className="hidden"
                    onChange={(e) => upload(j.work_order_id, e.target.files[0])} /></label>
              </div>
              {(atts[j.work_order_id] || []).length > 0 && (
                <div className="flex gap-1.5 mt-2">
                  {atts[j.work_order_id].map((a, i) => (
                    <img key={i} src={a.url} alt="attachment" className="w-12 h-12 object-cover rounded border border-line" />
                  ))}
                </div>
              )}
              {reports[j.work_order_id] && (
                <div className="card mt-2 text-sm">
                  <b>AI-drafted report</b>
                  <p className="mt-1">{reports[j.work_order_id] === "loading" ? "AI is drafting…" : reports[j.work_order_id]}</p>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
