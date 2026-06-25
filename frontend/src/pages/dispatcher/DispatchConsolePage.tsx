import { ScoreBar } from "@/components/ScoreBar";
import { useToast } from "@/components/Toast";
import { Assignments, WorkOrders, type Recommendation } from "@/lib/api";
import { useMutation, useQuery } from "@tanstack/react-query";
import { ArrowLeft, CheckCircle2, MapPin } from "lucide-react";
import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

const PROFILES = [
  { key: "default", label: "Balanced" },
  { key: "sla_first", label: "SLA-first" },
  { key: "travel_first", label: "Travel-first" },
];

const SUBSCORE_LABELS: Record<string, string> = {
  travel_eta: "Travel / ETA",
  sla_risk_margin: "SLA risk margin",
  network_criticality: "Network criticality",
  workload_balance: "Workload balance",
  performance_tech_ftf: "Tech FTF (category)",
  skill_proficiency: "Skill proficiency",
};

export function DispatchConsolePage() {
  const { id = "" } = useParams();
  const nav = useNavigate();
  const toast = useToast();
  const [profile, setProfile] = useState("default");

  const { data, isLoading, refetch } = useQuery({
    queryKey: ["dispatch", id, profile],
    queryFn: () => WorkOrders.dispatch(id, profile),
  });

  const confirm = useMutation({
    mutationFn: (techId: string) => Assignments.create(id, techId),
    onSuccess: (r) => {
      toast(`Slot locked — assignment ${r.data.state}.`, "success");
      setTimeout(() => nav("/schedule"), 700);
    },
    onError: (e: any) => {
      if (e?.response?.status === 409) {
        toast("That technician's slot was just taken. Re-dispatching…", "error");
        refetch();
      } else {
        toast("Could not confirm assignment.", "error");
      }
    },
  });

  if (isLoading || !data) return <div className="p-6 text-slate-400">Computing dispatch…</div>;

  const top = data.recommendations[0];
  const rest = data.recommendations.slice(1);

  return (
    <div className="p-6">
      <button onClick={() => nav(`/queue/${id}`)} className="mb-4 flex items-center gap-1 text-sm text-slate-500 hover:text-brand">
        <ArrowLeft className="h-4 w-4" /> Back to understanding
      </button>

      <div className="mb-4 flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-800">Dispatch console</h1>
          <p className="text-sm text-slate-500">
            <b className="text-slate-700">{data.eligible_count}</b> of {data.candidate_count} technicians eligible ·
            feasibility filter eliminated the rest (cert / zone / shift / parts)
          </p>
        </div>
        <div className="flex items-center gap-1 rounded-lg bg-white p-1 ring-1 ring-slate-200">
          {PROFILES.map((p) => (
            <button
              key={p.key}
              onClick={() => setProfile(p.key)}
              className={`rounded px-3 py-1 text-xs font-medium ${profile === p.key ? "bg-brand text-white" : "text-slate-500 hover:bg-slate-100"}`}
            >
              {p.label}
            </button>
          ))}
        </div>
      </div>

      {data.infeasible_reason && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">
          No eligible technician. {data.infeasible_reason}
        </div>
      )}

      {top && (
        <div className="rounded-2xl border-2 border-brand bg-white p-5 shadow-sm">
          <div className="mb-3 flex items-start justify-between">
            <div>
              <div className="flex items-center gap-2">
                <span className="rounded-full bg-brand px-2 py-0.5 text-xs font-bold text-white">RANK 1</span>
                <span className="text-lg font-semibold text-slate-800">{top.technician_name}</span>
              </div>
              <div className="mt-1 flex items-center gap-3 text-xs text-slate-500">
                <span className="flex items-center gap-1"><MapPin className="h-3 w-3" /> {top.eta_mins} min ETA</span>
                <span>SLA: <b className={top.expected_sla === "met" ? "text-emerald-600" : "text-amber-600"}>{top.expected_sla}</b></span>
              </div>
            </div>
            <div className="text-right">
              <div className="text-2xl font-bold tabular-nums text-brand">{top.dispatch_score.toFixed(3)}</div>
              <div className="text-[11px] text-slate-400">dispatch score</div>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-1.5 md:grid-cols-2">
            {Object.entries(top.sub_scores).map(([k, v]) => (
              <ScoreBar key={k} label={SUBSCORE_LABELS[k] ?? k} value={v as number} />
            ))}
          </div>

          <div className="mt-4 rounded-lg bg-slate-50 p-3 text-sm text-slate-700">
            <span className="text-xs font-semibold uppercase tracking-wide text-slate-400">Why this pick</span>
            <p className="mt-1">{top.reason}</p>
          </div>

          <button
            data-test="confirm-top"
            disabled={confirm.isPending}
            onClick={() => confirm.mutate(top.technician_id)}
            className="mt-4 flex w-full items-center justify-center gap-1 rounded-lg bg-brand py-2.5 text-sm font-semibold text-white hover:bg-brand-dark disabled:opacity-50"
          >
            <CheckCircle2 className="h-4 w-4" /> Confirm &amp; lock slot
          </button>
        </div>
      )}

      {rest.length > 0 && (
        <div className="mt-5">
          <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-400">Runner-ups</h3>
          <div className="space-y-2">
            {rest.map((r: Recommendation) => (
              <div key={r.technician_id} className="flex items-center justify-between rounded-xl border border-slate-200 bg-white px-4 py-2.5">
                <div className="flex items-center gap-3">
                  <span className="w-7 text-center text-xs font-bold text-slate-400">#{r.rank}</span>
                  <div>
                    <div className="text-sm font-medium text-slate-700">{r.technician_name}</div>
                    <div className="text-xs text-slate-400">{r.eta_mins} min · SLA {r.expected_sla}</div>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <span className="tabular-nums text-sm font-semibold text-slate-600">{r.dispatch_score.toFixed(3)}</span>
                  <button
                    onClick={() => confirm.mutate(r.technician_id)}
                    className="rounded-lg border border-slate-300 px-3 py-1 text-xs font-medium text-slate-600 hover:bg-slate-50"
                  >
                    Assign
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
