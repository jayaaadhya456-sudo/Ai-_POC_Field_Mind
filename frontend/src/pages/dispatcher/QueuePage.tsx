import { ConfidenceChip } from "@/components/ConfidenceChip";
import { PriorityPill } from "@/components/PriorityPill";
import { RoutingBadge } from "@/components/RoutingBadge";
import { SLATimer } from "@/components/SLATimer";
import { Demo, WorkOrders, type QueueItem } from "@/lib/api";
import { ago } from "@/lib/format";
import { useConfig } from "@/lib/useConfig";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, ChevronRight, Loader2, Search } from "lucide-react";
import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";

const STATUSES = ["", "received", "understood", "dispatched", "triage"];

export function QueuePage() {
  const nav = useNavigate();
  const qc = useQueryClient();
  const { brand, zones, domain, domains } = useConfig();
  const zoneOptions = ["", ...zones];
  const [zone, setZone] = useState("");
  const [status, setStatus] = useState("");
  const [q, setQ] = useState("");

  // In-app client switcher: flips the active domain pack + regenerates its world,
  // then refetches everything (config branding, zones, queue) — no docker editing.
  const switchClient = useMutation({
    mutationFn: (d: string) => Demo.switchDomain(d),
    onSuccess: () => {
      setZone("");
      setStatus("");
      qc.invalidateQueries();
    },
  });

  const { data = [], isLoading } = useQuery({
    queryKey: ["work-orders", zone, status],
    queryFn: () => WorkOrders.list({ zone: zone || undefined, status: status || undefined }),
    refetchInterval: 8000,
  });

  const rows = useMemo(
    () =>
      data.filter(
        (r) =>
          !q ||
          r.customer_name?.toLowerCase().includes(q.toLowerCase()) ||
          r.issue_type?.toLowerCase().includes(q.toLowerCase()) ||
          r.id.includes(q)
      ),
    [data, q]
  );

  function open(r: QueueItem) {
    if (r.status === "received") return; // not yet understood
    nav(`/queue/${r.id}`);
  }

  return (
    <div className="p-6">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-800">Work Order Queue</h1>
          <p className="text-sm text-slate-500">{rows.length} orders · click a row to review the AI understanding</p>
        </div>
      </div>

      <div className="mb-4 flex flex-wrap items-center gap-2">
        <div className="relative">
          <Search className="absolute left-2 top-2.5 h-4 w-4 text-slate-400" />
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search customer / issue / id"
            className="w-64 rounded-lg border border-slate-300 py-2 pl-8 pr-3 text-sm focus:border-brand focus:outline-none"
          />
        </div>
        <select value={zone} onChange={(e) => setZone(e.target.value)} className="rounded-lg border border-slate-300 px-3 py-2 text-sm">
          {zoneOptions.map((z) => (
            <option key={z} value={z}>{z || `All ${brand.zone_label.toLowerCase()}s`}</option>
          ))}
        </select>
        <select value={status} onChange={(e) => setStatus(e.target.value)} className="rounded-lg border border-slate-300 px-3 py-2 text-sm">
          {STATUSES.map((s) => (
            <option key={s} value={s}>{s || "All statuses"}</option>
          ))}
        </select>

        {/* Client (domain) switcher — flips the whole app + data, no docker editing */}
        {domains.length > 1 && (
          <div className="ml-auto flex items-center gap-2">
            {switchClient.isPending && (
              <span className="flex items-center gap-1 text-xs text-slate-500">
                <Loader2 className="h-3.5 w-3.5 animate-spin" /> Switching…
              </span>
            )}
            <select
              value={domain}
              disabled={switchClient.isPending}
              onChange={(e) => switchClient.mutate(e.target.value)}
              title="Switch client"
              className="rounded-lg border border-brand/40 bg-brand/5 px-3 py-2 text-sm font-medium text-brand focus:border-brand focus:outline-none disabled:opacity-50"
            >
              {domains.map((d) => (
                <option key={d.key} value={d.key}>Client: {d.label}</option>
              ))}
            </select>
          </div>
        )}
      </div>

      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-left text-xs uppercase tracking-wide text-slate-400">
            <tr>
              <th className="px-4 py-2 font-medium">Work order</th>
              <th className="px-4 py-2 font-medium">Customer / Issue</th>
              <th className="px-4 py-2 font-medium">Pri</th>
              <th className="px-4 py-2 font-medium">Routing</th>
              <th className="px-4 py-2 font-medium">SLA</th>
              <th className="px-4 py-2"></th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {isLoading && (
              <tr><td colSpan={6} className="px-4 py-8 text-center text-slate-400">Loading…</td></tr>
            )}
            {rows.map((r) => (
              <tr
                key={r.id}
                onClick={() => open(r)}
                data-test="queue-row"
                className={`${r.status === "received" ? "opacity-60" : "cursor-pointer hover:bg-slate-50"}`}
              >
                <td className="px-4 py-2">
                  <div className="flex items-center gap-2 font-mono text-xs text-slate-500">
                    {r.parent_incident_id && <AlertTriangle className="h-3.5 w-3.5 text-rose-500" />}
                    {r.id.slice(0, 8)}
                  </div>
                  <div className="text-[11px] text-slate-400">{ago(r.created_at)} · {r.source_channel}</div>
                </td>
                <td className="px-4 py-2">
                  <div className="font-medium text-slate-700">{r.customer_name}</div>
                  <div className="text-xs text-slate-500">
                    {r.issue_type ?? <span className="italic text-slate-400">awaiting understanding…</span>}
                  </div>
                </td>
                <td className="px-4 py-2"><PriorityPill value={r.priority} /></td>
                <td className="px-4 py-2">
                  <div className="flex items-center gap-2">
                    <RoutingBadge value={r.routing_decision} status={r.status} />
                    {r.overall_confidence != null && <ConfidenceChip value={r.overall_confidence} />}
                  </div>
                </td>
                <td className="px-4 py-2"><SLATimer createdAt={r.created_at} restoreMins={r.sla_restore_mins} /></td>
                <td className="px-4 py-2 text-right">
                  {r.status !== "received" && <ChevronRight className="h-4 w-4 text-slate-300" />}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
