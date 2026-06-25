import { Clock } from "lucide-react";

// Countdown from created_at + restore_mins. Red when < 60 min remain.
export function SLATimer({ createdAt, restoreMins }: { createdAt: string; restoreMins: number | null }) {
  if (!restoreMins) return <span className="text-xs text-slate-400">—</span>;
  const deadline = new Date(createdAt).getTime() + restoreMins * 60_000;
  const remainMin = Math.round((deadline - Date.now()) / 60_000);
  const tight = remainMin < 60;
  const breached = remainMin < 0;
  const cls = breached ? "text-rose-700 font-semibold" : tight ? "text-amber-700" : "text-slate-500";
  const label =
    breached
      ? `breach ${Math.abs(remainMin)}m`
      : remainMin < 120
        ? `${remainMin}m left`
        : `${Math.round(remainMin / 60)}h left`;
  return (
    <span className={`inline-flex items-center gap-1 text-xs ${cls}`}>
      <Clock className="h-3 w-3" /> {label}
    </span>
  );
}
