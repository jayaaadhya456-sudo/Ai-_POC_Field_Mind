import { Dashboard } from "@/lib/api";
import { ago, eur } from "@/lib/format";
import { useConfig } from "@/lib/useConfig";
import { useQuery } from "@tanstack/react-query";
import { ArrowDownRight, ArrowUpRight, TrendingUp } from "lucide-react";

const KPI_META: Record<string, { label: string; unit: "pct" | "secs" | "index"; higherBetter: boolean }> = {
  sla_compliance: { label: "SLA compliance", unit: "pct", higherBetter: true },
  first_time_fix: { label: "First-time fix", unit: "pct", higherBetter: true },
  dispatch_time_secs: { label: "Dispatch time", unit: "secs", higherBetter: false },
  utilization: { label: "Utilization", unit: "pct", higherBetter: true },
  travel_index: { label: "Travel index", unit: "index", higherBetter: false },
  manual_effort: { label: "Manual effort", unit: "index", higherBetter: false },
};

function fmt(v: number, unit: string): string {
  if (unit === "pct") return `${Math.round(v * 100)}%`;
  if (unit === "secs") return v >= 60 ? `${Math.round(v / 60)}m` : `${v}s`;
  return v.toFixed(2);
}

export function MetricsPage() {
  const { brand } = useConfig();
  const { data, isLoading } = useQuery({ queryKey: ["metrics"], queryFn: () => Dashboard.metrics(), refetchInterval: 8000 });
  if (isLoading || !data) return <div className="p-6 text-slate-400">Loading…</div>;

  return (
    <div className="p-6">
      <h1 className="mb-1 text-xl font-bold text-slate-800">Metrics</h1>
      <p className="mb-4 text-sm text-slate-500">Before / after the AI dispatch loop · {data.totals.outcomes} outcomes captured</p>

      {/* headline */}
      <div className="mb-6 flex items-center justify-between rounded-2xl bg-gradient-to-r from-brand to-brand-dark p-6 text-white">
        <div>
          <div className="flex items-center gap-2 text-sm opacity-80"><TrendingUp className="h-4 w-4" /> {brand.kpi_label}</div>
          <div className="mt-1 text-4xl font-bold">{eur(data.truck_roll_cost_saved_eur_month)}<span className="text-lg font-normal opacity-80"> / month</span></div>
        </div>
        <div className="text-right text-sm opacity-90">
          <div>{data.totals.completed} jobs completed</div>
          <div>{data.totals.assignments} assignments</div>
        </div>
      </div>

      {/* KPI grid */}
      <div className="mb-6 grid grid-cols-2 gap-3 md:grid-cols-3">
        {Object.entries(data.kpis).map(([key, val]) => {
          const meta = KPI_META[key] ?? { label: key, unit: "pct" as const, higherBetter: true };
          const improved = meta.higherBetter ? val.after >= val.before : val.after <= val.before;
          return (
            <div key={key} className="rounded-xl border border-slate-200 bg-white p-4">
              <div className="text-[11px] uppercase tracking-wide text-slate-400">{meta.label}</div>
              <div className="mt-1 flex items-end gap-2">
                <span className="text-2xl font-bold text-slate-800">{fmt(val.after, meta.unit)}</span>
                <span className={`mb-1 flex items-center text-xs ${improved ? "text-emerald-600" : "text-rose-600"}`}>
                  {improved ? <ArrowUpRight className="h-3 w-3" /> : <ArrowDownRight className="h-3 w-3" />}
                  from {fmt(val.before, meta.unit)}
                </span>
              </div>
            </div>
          );
        })}
      </div>

      {/* decision audit */}
      <h2 className="mb-2 text-sm font-semibold text-slate-700">Recent decisions (audit trail)</h2>
      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-left text-xs uppercase tracking-wide text-slate-400">
            <tr>
              <th className="px-4 py-2 font-medium">Agent</th>
              <th className="px-4 py-2 font-medium">Action</th>
              <th className="px-4 py-2 font-medium">Summary</th>
              <th className="px-4 py-2 font-medium">When</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {data.recent_decisions.map((d) => (
              <tr key={d.id}>
                <td className="px-4 py-2">
                  <span className="rounded bg-slate-100 px-1.5 py-0.5 text-xs font-medium capitalize text-slate-600">{d.agent}</span>
                </td>
                <td className="px-4 py-2 text-xs capitalize text-slate-600">{d.action}</td>
                <td className="px-4 py-2 text-xs text-slate-500">
                  {d.chosen?.technician_name
                    ? `→ ${d.chosen.technician_name} (score ${d.chosen.dispatch_score?.toFixed?.(3) ?? "—"})`
                    : d.chosen?.label ?? d.chosen?.routing_decision ?? "—"}
                </td>
                <td className="px-4 py-2 text-xs text-slate-400">{ago(d.created_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
