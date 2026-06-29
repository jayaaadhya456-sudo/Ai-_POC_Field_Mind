import { useCallback, useEffect, useState } from "react";
import { get, pct } from "../api";

export default function Analytics({ bump }) {
  const [ba, setBa] = useState(null);
  const [kpi, setKpi] = useState(null);
  const [summary, setSummary] = useState("");

  const load = useCallback(async () => {
    setBa(await get("/analytics/before-after").catch((e) => ({ note: e.detail || String(e) })));
    setKpi(await get("/analytics/kpis"));
  }, []);
  useEffect(() => { load(); }, [load, bump]);

  const managerSummary = async () => {
    setSummary("Summarizing…");
    setSummary((await get("/analytics/summary")).summary);
  };

  const rows = ba?.deltas ? [
    ["Avg travel / job (min)", ba.before.avg_travel_min, ba.after.avg_travel_min, ba.deltas.avg_travel_min, true],
    ["First-time-fix (skill+parts)", pct(ba.before.ftfr_proxy), pct(ba.after.ftfr_proxy), ba.deltas.ftfr_proxy],
    ["SLA compliance", pct(ba.before.sla_compliance), pct(ba.after.sla_compliance), ba.deltas.sla_compliance],
    ["Technician utilization", pct(ba.before.utilization), pct(ba.after.utilization), ba.deltas.utilization],
    ["Jobs / technician", ba.before.jobs_per_tech, ba.after.jobs_per_tech, ba.deltas.jobs_per_tech],
  ] : [];

  const deltaText = (d) => d.delta_pts !== undefined ? `${d.delta_pts > 0 ? "+" : ""}${d.delta_pts} pts`
    : d.delta_pct !== undefined ? `${d.delta_pct > 0 ? "+" : ""}${d.delta_pct}%` : "";

  return (
    <div className="panel h-full overflow-auto">
      <div className="flex justify-between items-center">
        <h2 className="text-base font-semibold">Before (manual) vs After (FieldMind AI) — same workload</h2>
        <button className="btn-ghost btn-sm" onClick={load}>Refresh</button>
      </div>
      {ba?.deltas ? (
        <>
          <div className="text-muted text-sm mb-2 mt-2">Same {ba.jobs} open jobs · solver: {ba.solver}</div>
          <table className="w-full text-sm">
            <thead><tr className="text-muted text-xs uppercase">
              <th className="text-left py-2">Metric</th><th className="text-left">Before (manual)</th>
              <th className="text-left">After (FieldMind)</th><th className="text-left">Δ</th></tr></thead>
            <tbody>
              {rows.map(([l, b, a, d, lower]) => {
                const good = lower ? parseFloat(a) <= parseFloat(b) : true;
                return <tr key={l} className="border-t border-line">
                  <td className="py-2">{l}</td><td>{b}</td><td className="font-bold">{a}</td>
                  <td className={good ? "text-good" : "text-bad"}>{deltaText(d)}</td></tr>;
              })}
            </tbody>
          </table>
        </>
      ) : <div className="text-muted mt-2">{ba?.note || "Loading…"}</div>}

      <h2 className="text-base font-semibold mt-5 mb-2">Live KPIs</h2>
      {kpi && <div className="grid gap-3" style={{ gridTemplateColumns: "repeat(auto-fit,minmax(150px,1fr))" }}>
        {[["FTFR (historical)", pct(kpi.ftfr)], ["SLA compliance", pct(kpi.sla_compliance)],
          ["Avg CSAT", kpi.avg_csat + " / 5"], ["Utilization", pct(kpi.technician_utilization)],
          ["Active techs", kpi.active_technicians], ["Open now", kpi.open_now]].map(([l, v]) => (
          <div key={l} className="card"><div className="text-2xl font-extrabold">{v}</div>
            <div className="text-muted text-xs mt-1">{l}</div></div>
        ))}
      </div>}

      <h2 className="text-base font-semibold mt-5 mb-2">Manager copilot</h2>
      <button className="btn btn-sm" onClick={managerSummary}>Summarize the morning + flag risks</button>
      {summary && <div className="text-sm mt-2.5 whitespace-pre-wrap">{summary}</div>}
    </div>
  );
}
