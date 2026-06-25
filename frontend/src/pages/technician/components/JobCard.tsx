import { PriorityPill } from "@/components/PriorityPill";
import { type TechAssignment } from "@/lib/api";
import { ChevronRight, MapPin } from "lucide-react";

const STATE_LABEL: Record<string, string> = {
  proposed: "New", notified: "New", accepted: "Accepted", en_route: "En route",
  on_site: "On site", completed: "Done", declined: "Declined", cancelled: "Cancelled",
};

export function JobCard({ job, onClick }: { job: TechAssignment; onClick: () => void }) {
  return (
    <button
      onClick={onClick}
      className="flex w-full items-center gap-3 rounded-xl border border-slate-200 bg-white p-4 text-left active:bg-slate-50"
    >
      <div className="flex-1">
        <div className="mb-1 flex items-center gap-2">
          <PriorityPill value={job.priority} />
          <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-medium uppercase text-slate-500">
            {STATE_LABEL[job.state] ?? job.state}
          </span>
        </div>
        <div className="text-sm font-semibold text-slate-800">{job.issue_type ?? "Service job"}</div>
        <div className="mt-0.5 flex items-center gap-1 text-xs text-slate-500">
          <MapPin className="h-3 w-3" /> {job.site_address} · {job.zone}
        </div>
        {job.eta_mins != null && <div className="mt-1 text-xs text-slate-400">{job.eta_mins} min away</div>}
      </div>
      <ChevronRight className="h-5 w-5 text-slate-300" />
    </button>
  );
}
