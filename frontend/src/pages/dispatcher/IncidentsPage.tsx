import { useToast } from "@/components/Toast";
import { Demo, Incidents } from "@/lib/api";
import { ago } from "@/lib/format";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, Radio, Siren } from "lucide-react";

export function IncidentsPage() {
  const qc = useQueryClient();
  const toast = useToast();
  const { data = [], isLoading } = useQuery({
    queryKey: ["incidents"],
    queryFn: () => Incidents.list(),
    refetchInterval: 6000,
  });

  const inject = useMutation({
    mutationFn: () => Demo.injectMassOutage(),
    onSuccess: () => {
      toast("Mass-outage cluster injected — correlation worker will collapse it within ~30s.", "info");
      setTimeout(() => qc.invalidateQueries({ queryKey: ["incidents"] }), 1500);
    },
  });

  return (
    <div className="p-6">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-800">Incidents</h1>
          <p className="text-sm text-slate-500">Correlated parent incidents — one outage, not fifty tickets</p>
        </div>
        <button
          onClick={() => inject.mutate()}
          disabled={inject.isPending}
          className="flex items-center gap-1 rounded-lg bg-slate-800 px-3 py-2 text-sm font-semibold text-white hover:bg-slate-900 disabled:opacity-50"
        >
          <Siren className="h-4 w-4" /> Simulate mass outage
        </button>
      </div>

      {isLoading && <div className="text-slate-400">Loading…</div>}
      {!isLoading && data.length === 0 && (
        <div className="rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center text-sm text-slate-400">
          No correlated incidents yet. Run the correlation worker and simulate a mass outage.
        </div>
      )}

      <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
        {data.map((inc) => (
          <div key={inc.parent_id} className={`rounded-xl border bg-white p-5 ${inc.major ? "border-rose-300 ring-1 ring-rose-100" : "border-slate-200"}`}>
            <div className="mb-2 flex items-center justify-between">
              <span className="flex items-center gap-2 text-sm font-semibold text-slate-800">
                <Radio className="h-4 w-4 text-brand" /> {inc.zone ?? "—"}
              </span>
              {inc.major && (
                <span className="flex items-center gap-1 rounded bg-rose-600 px-1.5 py-0.5 text-[10px] font-bold text-white">
                  <AlertTriangle className="h-3 w-3" /> MAJOR INCIDENT
                </span>
              )}
            </div>
            <div className="grid grid-cols-2 gap-2 text-sm">
              <div className="rounded-lg bg-slate-50 p-2 text-center">
                <div className="text-2xl font-bold text-slate-800">{inc.alarm_count}</div>
                <div className="text-[11px] text-slate-400">alarms fused</div>
              </div>
              <div className="rounded-lg bg-slate-50 p-2 text-center">
                <div className="text-2xl font-bold text-slate-800">{inc.tickets}</div>
                <div className="text-[11px] text-slate-400">linked tickets</div>
              </div>
            </div>
            <div className="mt-3 font-mono text-[11px] text-slate-400">#{inc.parent_id.slice(0, 8)} · {ago(inc.latest)}</div>
          </div>
        ))}
      </div>
    </div>
  );
}
