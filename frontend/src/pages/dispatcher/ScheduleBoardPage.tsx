import { useToast } from "@/components/Toast";
import { Demo, Reschedule, Schedule, type RescheduleOption } from "@/lib/api";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, Check, Zap } from "lucide-react";
import { useState } from "react";

const DAY_START = 8 * 60; // 08:00
const DAY_END = 18 * 60; // 18:00
const SPAN = DAY_END - DAY_START;

function minsOfDay(iso: string | null): number {
  if (!iso) return DAY_START;
  const d = new Date(iso);
  return d.getHours() * 60 + d.getMinutes();
}

const PRI_BG: Record<string, string> = {
  P1: "bg-rose-500", P2: "bg-amber-500", P3: "bg-slate-400", P4: "bg-slate-300",
};

export function ScheduleBoardPage() {
  const qc = useQueryClient();
  const toast = useToast();
  const [runId, setRunId] = useState<string | null>(null);
  const [options, setOptions] = useState<RescheduleOption[]>([]);
  const [banner, setBanner] = useState<string | null>(null);

  const { data: board = [] } = useQuery({
    queryKey: ["schedule"],
    queryFn: () => Schedule.get(),
    refetchInterval: 6000,
  });

  const trigger = useMutation({
    mutationFn: async () => {
      const em = await Demo.injectEmergency();
      const rs = await Reschedule.fromEvent(em.event_id);
      return { em, rs };
    },
    onSuccess: ({ em, rs }) => {
      setBanner(`P1 emergency in ${em.zone} — Agent 3 re-planned the affected slice.`);
      setRunId(rs.run_id);
      setOptions(rs.options);
      qc.invalidateQueries({ queryKey: ["schedule"] });
    },
    onError: () => toast("Could not inject emergency.", "error"),
  });

  const apply = useMutation({
    mutationFn: (idx: number) => Reschedule.apply(runId!, idx),
    onSuccess: (r: any) => {
      toast(`Applied — ${r.assignments_changed} assignment(s) re-planned.`, "success");
      setOptions([]);
      setBanner(null);
      qc.invalidateQueries({ queryKey: ["schedule"] });
    },
  });

  return (
    <div className="p-6">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-800">Schedule board</h1>
          <p className="text-sm text-slate-500">Live technician timeline · {board.length} technicians with active jobs</p>
        </div>
        <button
          onClick={() => trigger.mutate()}
          disabled={trigger.isPending}
          className="flex items-center gap-1 rounded-lg bg-rose-600 px-3 py-2 text-sm font-semibold text-white hover:bg-rose-700 disabled:opacity-50"
        >
          <Zap className="h-4 w-4" /> Inject P1 emergency
        </button>
      </div>

      {banner && (
        <div className="mb-4 flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm font-medium text-rose-700">
          <AlertTriangle className="h-4 w-4" /> {banner}
        </div>
      )}

      {/* timeline */}
      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
        <div className="flex border-b border-slate-100 bg-slate-50 pl-40 pr-4 text-[11px] text-slate-400">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="flex-1 py-1 text-center">{8 + i * 2}:00</div>
          ))}
        </div>
        {board.length === 0 && <div className="px-4 py-8 text-center text-slate-400">No active assignments on the board.</div>}
        {board.map((row) => (
          <div key={row.technician_id} className="flex items-center border-b border-slate-50 last:border-0">
            <div className="w-40 shrink-0 px-4 py-3">
              <div className="truncate text-sm font-medium text-slate-700">{row.technician_name}</div>
              <div className="text-[11px] text-slate-400">{row.zone}</div>
            </div>
            <div className="relative h-12 flex-1">
              {row.jobs.map((j) => {
                const start = Math.max(DAY_START, minsOfDay(j.scheduled_start));
                const end = Math.min(DAY_END, minsOfDay(j.scheduled_end));
                const left = ((start - DAY_START) / SPAN) * 100;
                const width = Math.max(4, ((end - start) / SPAN) * 100);
                return (
                  <div
                    key={j.assignment_id}
                    title={`${j.issue_type ?? "job"} · ${j.state}`}
                    className={`absolute top-2 flex h-8 items-center overflow-hidden rounded px-2 text-[10px] font-medium text-white ${PRI_BG[j.priority ?? "P3"]}`}
                    style={{ left: `${left}%`, width: `${width}%` }}
                  >
                    {j.priority} · {j.issue_type?.split("–")[0]?.trim() ?? "job"}
                  </div>
                );
              })}
            </div>
          </div>
        ))}
      </div>

      {/* reschedule options */}
      {options.length > 0 && (
        <div className="mt-6">
          <h3 className="mb-2 text-sm font-semibold text-slate-700">
            Agent 3 — {options.length} trade-off option{options.length > 1 ? "s" : ""}
          </h3>
          <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
            {options.map((o, i) => (
              <div
                key={o.index}
                className={`rounded-xl border bg-white p-4 ${i === 0 ? "border-brand ring-1 ring-brand/30" : "border-slate-200"}`}
              >
                <div className="mb-1 flex items-center justify-between">
                  <span className="text-sm font-semibold text-slate-800">{o.label}</span>
                  {i === 0 && <span className="rounded bg-brand/10 px-1.5 py-0.5 text-[10px] font-bold text-brand">RECOMMENDED</span>}
                </div>
                <div className="mb-2 space-y-0.5 text-xs text-slate-500">
                  <div>Assignments changed: <b className="text-slate-700">{o.assignments_changed}</b></div>
                  <div>Travel saved: <b className="text-slate-700">{o.travel_saved_mins} min</b></div>
                  <div>SLA: <b className="text-slate-700">{o.sla_improvement}</b></div>
                  <div>Confidence: <b className="text-slate-700">{Math.round(o.confidence * 100)}%</b></div>
                </div>
                <p className="mb-3 text-xs text-slate-600">{o.reason}</p>
                <button
                  onClick={() => apply.mutate(o.index)}
                  disabled={apply.isPending}
                  className="flex w-full items-center justify-center gap-1 rounded-lg bg-brand py-1.5 text-xs font-semibold text-white hover:bg-brand-dark disabled:opacity-50"
                >
                  <Check className="h-3.5 w-3.5" /> Apply
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
