import { Technicians } from "@/lib/api";
import { useQuery } from "@tanstack/react-query";
import { Inbox } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { JobCard } from "./components/JobCard";
import { selectedTechId } from "./useTechnician";

export function TechnicianHomePage() {
  const nav = useNavigate();
  const techId = selectedTechId()!;
  const { data = [], isLoading } = useQuery({
    queryKey: ["tech-assignments", techId],
    queryFn: () => Technicians.assignments(techId),
    refetchInterval: 5000,
  });

  const active = data.filter((j) => !["completed", "declined", "cancelled"].includes(j.state));
  const past = data.filter((j) => ["completed", "declined", "cancelled"].includes(j.state));

  return (
    <div>
      <h1 className="mb-1 text-lg font-bold text-slate-800">My jobs</h1>
      <p className="mb-4 text-xs text-slate-500">{active.length} active · {past.length} closed</p>

      {isLoading && <div className="text-slate-400">Loading…</div>}
      {!isLoading && active.length === 0 && (
        <div className="flex flex-col items-center rounded-xl border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-400">
          <Inbox className="mb-2 h-6 w-6" /> No active jobs assigned.
        </div>
      )}

      <div className="space-y-2">
        {active.map((j) => (
          <JobCard key={j.assignment_id} job={j} onClick={() => nav(`/t/job/${j.assignment_id}`)} />
        ))}
      </div>

      {past.length > 0 && (
        <>
          <div className="mb-2 mt-6 text-xs font-semibold uppercase tracking-wide text-slate-400">Recent</div>
          <div className="space-y-2 opacity-70">
            {past.slice(0, 5).map((j) => (
              <JobCard key={j.assignment_id} job={j} onClick={() => nav(`/t/job/${j.assignment_id}`)} />
            ))}
          </div>
        </>
      )}
    </div>
  );
}
