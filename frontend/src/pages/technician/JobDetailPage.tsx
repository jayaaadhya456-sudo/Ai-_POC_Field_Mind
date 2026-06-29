import { PriorityPill } from "@/components/PriorityPill";
import { useToast } from "@/components/Toast";
import { Assignments, Outcomes, Technicians, type TechAssignment } from "@/lib/api";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Check, MapPin, Package, Star, Wrench, X } from "lucide-react";
import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { StatusStepper } from "./components/StatusStepper";
import { selectedTechId } from "./useTechnician";

// What the technician can do next, given the current state.
const NEXT_ACTION: Record<string, { to: string; label: string }> = {
  accepted: { to: "en_route", label: "Start driving (en route)" },
  en_route: { to: "on_site", label: "I've arrived (on site)" },
  on_site: { to: "completed", label: "Complete job" },
};

export function TechnicianJobDetailPage() {
  const { id = "" } = useParams();
  const nav = useNavigate();
  const toast = useToast();
  const qc = useQueryClient();
  const techId = selectedTechId()!;
  const [declineOpen, setDeclineOpen] = useState(false);
  const [declineReason, setDeclineReason] = useState("vehicle issue");
  const [completeOpen, setCompleteOpen] = useState(false);
  const [ftf, setFtf] = useState(true);
  const [rating, setRating] = useState(5);

  const { data = [] } = useQuery({
    queryKey: ["tech-assignments", techId],
    queryFn: () => Technicians.assignments(techId),
    refetchInterval: 5000,
  });
  const job: TechAssignment | undefined = data.find((j) => j.assignment_id === id);

  const invalidate = () => qc.invalidateQueries({ queryKey: ["tech-assignments", techId] });

  const setStatus = useMutation({
    mutationFn: ({ to, reason }: { to: string; reason?: string }) => Assignments.setStatus(id, to, reason),
    onSuccess: (data, vars) => {
      invalidate();
      if (vars.to === "declined") {
        toast(
          data?.reassigned_to
            ? `Declined — auto-reassigned to ${data.reassigned_to.name}.`
            : "Declined — no eligible technician, returned to dispatch queue.",
          "info",
        );
        setTimeout(() => nav("/t"), 900);
      } else if (vars.to === "completed") {
        setCompleteOpen(true);
      } else {
        toast(`Status → ${vars.to.replace("_", " ")}`, "success");
      }
    },
    onError: () => toast("Could not update status.", "error"),
  });

  const submitOutcome = useMutation({
    mutationFn: () => Outcomes.create(id, ftf, rating),
    onSuccess: () => {
      toast("Job completed — outcome recorded.", "success");
      setCompleteOpen(false);
      invalidate();
      setTimeout(() => nav("/t"), 600);
    },
  });

  if (!job) return <div className="text-slate-400">Loading job…</div>;
  const next = NEXT_ACTION[job.state];
  const canRespond = job.state === "notified" || job.state === "proposed";

  return (
    <div>
      <button onClick={() => nav("/t")} className="mb-3 flex items-center gap-1 text-sm text-slate-500">
        <ArrowLeft className="h-4 w-4" /> Back
      </button>

      <div className="rounded-2xl border border-slate-200 bg-white p-4">
        <div className="mb-2 flex items-center gap-2">
          <PriorityPill value={job.priority} />
          <span className="text-xs text-slate-400">{job.customer_name}</span>
        </div>
        <h1 className="text-base font-bold text-slate-800">{job.issue_type ?? "Service job"}</h1>
        <div className="mt-1 flex items-center gap-1 text-sm text-slate-500">
          <MapPin className="h-4 w-4" /> {job.site_address} · {job.zone}
        </div>
        {job.eta_mins != null && <div className="mt-1 text-xs text-slate-400">~{job.eta_mins} min travel</div>}

        {job.required_skills.length > 0 && (
          <div className="mt-3">
            <div className="mb-1 flex items-center gap-1 text-xs font-medium text-slate-500"><Wrench className="h-3 w-3" /> Skills</div>
            <div className="flex flex-wrap gap-1">
              {job.required_skills.map((s) => (
                <span key={s} className="rounded bg-brand/10 px-1.5 py-0.5 font-mono text-[11px] text-brand">{s}</span>
              ))}
            </div>
          </div>
        )}
        {job.spare_parts.length > 0 && (
          <div className="mt-3">
            <div className="mb-1 flex items-center gap-1 text-xs font-medium text-slate-500"><Package className="h-3 w-3" /> Parts to load</div>
            <div className="flex flex-wrap gap-1">
              {job.spare_parts.map((p) => (
                <span key={p} className="rounded bg-emerald-50 px-1.5 py-0.5 font-mono text-[11px] text-emerald-700">✓ {p}</span>
              ))}
            </div>
          </div>
        )}
        {job.reason && <div className="mt-3 rounded-lg bg-slate-50 p-2 text-xs text-slate-500">{job.reason}</div>}
      </div>

      {/* status stepper */}
      <div className="mt-4 rounded-2xl border border-slate-200 bg-white p-4">
        <StatusStepper state={job.state} />
      </div>

      {/* actions */}
      <div className="mt-4 space-y-2">
        {canRespond && (
          <div className="flex gap-2">
            <button
              onClick={() => setStatus.mutate({ to: "accepted" })}
              className="flex flex-1 items-center justify-center gap-1 rounded-xl bg-brand py-3 text-sm font-semibold text-white"
            >
              <Check className="h-4 w-4" /> Accept
            </button>
            <button
              onClick={() => setDeclineOpen(true)}
              className="flex flex-1 items-center justify-center gap-1 rounded-xl border border-rose-300 py-3 text-sm font-semibold text-rose-600"
            >
              <X className="h-4 w-4" /> Decline
            </button>
          </div>
        )}
        {next && (
          <button
            onClick={() => setStatus.mutate({ to: next.to })}
            className="w-full rounded-xl bg-brand py-3 text-sm font-semibold text-white"
          >
            {next.label}
          </button>
        )}
        {["completed", "declined", "cancelled"].includes(job.state) && (
          <div className="rounded-xl bg-slate-100 py-3 text-center text-sm text-slate-500 capitalize">{job.state}</div>
        )}
      </div>

      {/* decline modal */}
      {declineOpen && (
        <Modal title="Decline job" onClose={() => setDeclineOpen(false)}>
          <label className="mb-1 block text-xs text-slate-500">Reason</label>
          <select value={declineReason} onChange={(e) => setDeclineReason(e.target.value)} className="mb-4 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
            <option>vehicle issue</option>
            <option>running late on prior job</option>
            <option>missing part</option>
            <option>safety concern</option>
          </select>
          <button
            onClick={() => { setDeclineOpen(false); setStatus.mutate({ to: "declined", reason: declineReason }); }}
            className="w-full rounded-xl bg-rose-600 py-2.5 text-sm font-semibold text-white"
          >
            Confirm decline
          </button>
        </Modal>
      )}

      {/* completion outcome modal */}
      {completeOpen && (
        <Modal title="Job outcome" onClose={() => setCompleteOpen(false)}>
          <div className="mb-3">
            <div className="mb-1 text-xs text-slate-500">Fixed first time?</div>
            <div className="flex gap-2">
              <button onClick={() => setFtf(true)} className={`flex-1 rounded-lg py-2 text-sm ${ftf ? "bg-brand text-white" : "bg-slate-100 text-slate-600"}`}>Yes</button>
              <button onClick={() => setFtf(false)} className={`flex-1 rounded-lg py-2 text-sm ${!ftf ? "bg-rose-500 text-white" : "bg-slate-100 text-slate-600"}`}>No</button>
            </div>
          </div>
          <div className="mb-4">
            <div className="mb-1 text-xs text-slate-500">Customer rating</div>
            <div className="flex gap-1">
              {[1, 2, 3, 4, 5].map((n) => (
                <button key={n} onClick={() => setRating(n)}>
                  <Star className={`h-7 w-7 ${n <= rating ? "fill-amber-400 text-amber-400" : "text-slate-300"}`} />
                </button>
              ))}
            </div>
          </div>
          <button onClick={() => submitOutcome.mutate()} disabled={submitOutcome.isPending} className="w-full rounded-xl bg-brand py-2.5 text-sm font-semibold text-white disabled:opacity-50">
            Submit &amp; finish
          </button>
        </Modal>
      )}
    </div>
  );
}

function Modal({ title, children, onClose }: { title: string; children: React.ReactNode; onClose: () => void }) {
  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-black/40 p-4" onClick={onClose}>
      <div className="w-full max-w-md rounded-2xl bg-white p-5" onClick={(e) => e.stopPropagation()}>
        <div className="mb-3 text-sm font-semibold text-slate-800">{title}</div>
        {children}
      </div>
    </div>
  );
}
