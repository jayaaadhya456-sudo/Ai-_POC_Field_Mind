import { ConfidenceChip } from "@/components/ConfidenceChip";
import { PriorityPill } from "@/components/PriorityPill";
import { RoutingBadge } from "@/components/RoutingBadge";
import { useToast } from "@/components/Toast";
import { WorkOrders, type Understanding } from "@/lib/api";
import { mins, pct } from "@/lib/format";
import { useConfig } from "@/lib/useConfig";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, ArrowRight, ShieldAlert } from "lucide-react";
import { useEffect } from "react";
import { useNavigate, useParams } from "react-router-dom";

function Field({ label, children, conf }: { label: string; children: React.ReactNode; conf?: number }) {
  return (
    <div className="flex items-start justify-between border-b border-slate-100 py-2">
      <div>
        <div className="text-[11px] uppercase tracking-wide text-slate-400">{label}</div>
        <div className="text-sm text-slate-700">{children}</div>
      </div>
      {conf !== undefined && <ConfidenceChip value={conf} />}
    </div>
  );
}

export function UnderstandingConsolePage() {
  const { id = "" } = useParams();
  const nav = useNavigate();
  const toast = useToast();
  const qc = useQueryClient();
  const { brand } = useConfig();

  const { data: wo, isLoading } = useQuery({
    queryKey: ["work-order", id],
    queryFn: () => WorkOrders.get(id),
  });

  // Run Agent 1 if not yet understood.
  const understand = useMutation({
    mutationFn: () => WorkOrders.understand(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["work-order", id] }),
  });

  useEffect(() => {
    if (wo && !wo.understanding && !understand.isPending) understand.mutate();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [wo?.id]);

  if (isLoading || !wo) return <div className="p-6 text-slate-400">Loading…</div>;
  const u: Understanding | null = wo.understanding;

  return (
    <div className="p-6">
      <button onClick={() => nav("/queue")} className="mb-4 flex items-center gap-1 text-sm text-slate-500 hover:text-brand">
        <ArrowLeft className="h-4 w-4" /> Back to queue
      </button>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* LEFT — raw work order */}
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-400">Incoming work order</h2>
          <div className="mb-2 text-sm">
            <span className="font-medium text-slate-700">{wo.customer?.name}</span>
            <span className="ml-2 rounded bg-slate-100 px-1.5 py-0.5 text-xs text-slate-500">{wo.customer?.tier}</span>
          </div>
          <div className="mb-3 text-xs text-slate-500">{wo.site?.address} · {wo.site?.zone} · via {wo.source_channel}</div>
          <div className="rounded-lg bg-slate-50 p-3 text-sm italic text-slate-700">“{wo.raw_text}”</div>
          {wo.language && <div className="mt-2 text-xs text-slate-400">Detected language: {wo.language}</div>}
        </div>

        {/* RIGHT — AI understanding */}
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-400">AI understanding</h2>
            <div className="flex items-center gap-2">
              <RoutingBadge value={wo.routing_decision} />
              <ConfidenceChip value={wo.overall_confidence} />
            </div>
          </div>

          {!u && <div className="py-8 text-center text-slate-400">Running Agent 1…</div>}
          {u && (
            <>
              <Field label="Issue type" conf={u.issue_type.confidence}>
                {u.issue_type.value} <span className="ml-1 font-mono text-xs text-slate-400">{u.issue_type.taxonomy_id}</span>
              </Field>
              <Field label="Priority" conf={u.priority.confidence}>
                <span className="inline-flex items-center gap-2">
                  <PriorityPill value={u.priority.value} />
                  <span className="text-xs text-slate-500">{u.priority.drivers.join(" · ")}</span>
                </span>
              </Field>
              <Field label="Root causes">
                <ul className="space-y-0.5">
                  {u.root_cause_candidates.map((c, i) => (
                    <li key={i} className="flex items-center justify-between gap-3 text-xs">
                      <span>{c.value}</span>
                      <span className="text-slate-400">{pct(c.confidence)}</span>
                    </li>
                  ))}
                </ul>
              </Field>
              <Field label="SLA target (from policy)">
                respond {mins(u.sla_target.response_mins)} · restore {mins(u.sla_target.restore_mins)}
              </Field>
              <Field label="Required skills">
                <div className="flex flex-wrap gap-1">
                  {u.required_skills.map((s) => (
                    <span key={s.code} className="rounded bg-brand/10 px-1.5 py-0.5 font-mono text-[11px] text-brand">{s.code}</span>
                  ))}
                </div>
              </Field>
              <Field label="Estimated duration" conf={u.est_duration_min.confidence}>
                {u.est_duration_min.value} min ({u.est_duration_min.range?.join("–")})
              </Field>
              <Field label="Recommended parts">
                <div className="flex flex-wrap gap-1">
                  {u.spare_parts.map((p) => (
                    <span key={p.code} className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[11px] text-slate-600">{p.code}</span>
                  ))}
                </div>
              </Field>

              {/* impact (domain-neutral: telecom customers / renewable kW / facilities occupants) */}
              <div className="mt-3 rounded-lg bg-amber-50 p-3 text-xs text-amber-900 ring-1 ring-amber-100">
                <div className="mb-1 flex items-center justify-between">
                  <span className="font-semibold">{brand.impact_title}</span>
                  {u.impact?.headline && <span className="font-semibold">{u.impact.headline}</span>}
                </div>
                <div className="grid grid-cols-2 gap-1">
                  {u.impact
                    ? u.impact.factors.map((f, i) => (
                        <span key={i}>{f.label}: <b>{f.value}</b></span>
                      ))
                    : (
                      <>
                        <span>Customers affected: <b>{u.network_impact.estimated_customers_affected}</b></span>
                        <span>Enterprise: <b>{u.network_impact.enterprise_customers}</b></span>
                        <span>Backhaul: <b>{u.network_impact.tower_backhaul_impacted ? "yes" : "no"}</b></span>
                        <span>Revenue risk: <b className="uppercase">{u.network_impact.revenue_risk}</b></span>
                      </>
                    )}
                </div>
              </div>

              {/* dispatch readiness */}
              <div className="mt-3 flex items-center justify-between rounded-lg bg-slate-50 p-3 text-sm">
                <span className="flex items-center gap-2 text-slate-600">
                  <ShieldAlert className="h-4 w-4 text-slate-400" /> Dispatch readiness
                </span>
                <span className="flex items-center gap-2">
                  <b className={u.dispatch_readiness.score >= 0.8 ? "text-emerald-600" : "text-amber-600"}>
                    {pct(u.dispatch_readiness.score)}
                  </b>
                  {u.dispatch_readiness.blockers.length > 0 && (
                    <span className="text-xs text-rose-600">{u.dispatch_readiness.blockers.join(", ")}</span>
                  )}
                </span>
              </div>

              <div className="mt-5 flex gap-2">
                <button
                  onClick={() => nav(`/dispatch/${id}`)}
                  className="flex flex-1 items-center justify-center gap-1 rounded-lg bg-brand py-2 text-sm font-semibold text-white hover:bg-brand-dark"
                >
                  Confirm &amp; dispatch <ArrowRight className="h-4 w-4" />
                </button>
                <button
                  onClick={() => toast("Override captured as a training signal.", "info")}
                  className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-600 hover:bg-slate-50"
                >
                  Override
                </button>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
