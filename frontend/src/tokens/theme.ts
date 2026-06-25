// Semantic colours shared across every screen (docs/frontend_build §4).
// green >= 90%, amber 70-89%, red < 70%.
export const routing: Record<string, string> = {
  auto_proceed: "bg-blue-50 text-blue-700 ring-1 ring-blue-200",
  dispatcher_review: "bg-amber-50 text-amber-800 ring-1 ring-amber-200",
  human_triage: "bg-rose-50 text-rose-700 ring-1 ring-rose-200",
};

export const statusColor: Record<string, string> = {
  received: "bg-slate-100 text-slate-600 ring-1 ring-slate-200",
  understood: "bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200",
  dispatched: "bg-blue-50 text-blue-700 ring-1 ring-blue-200",
  assigned: "bg-blue-50 text-blue-700 ring-1 ring-blue-200",
  triage: "bg-rose-50 text-rose-700 ring-1 ring-rose-200",
  completed: "bg-slate-100 text-slate-500 ring-1 ring-slate-200",
};

export const priority: Record<string, string> = {
  P1: "bg-rose-600 text-white",
  P2: "bg-amber-500 text-white",
  P3: "bg-slate-300 text-slate-800",
  P4: "bg-slate-200 text-slate-700",
};

export function confidenceColor(v: number): string {
  return v >= 0.9 ? "bg-emerald-500" : v >= 0.7 ? "bg-amber-500" : "bg-rose-500";
}
