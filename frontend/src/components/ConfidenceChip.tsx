import { confidenceColor } from "@/tokens/theme";

// Confidence is never null in the UI (bug-prevention rule #9): a missing value
// renders as a low, flagged chip.
export function ConfidenceChip({ value }: { value: number | null | undefined }) {
  const v = value ?? 0;
  const pct = Math.round(v * 100);
  return (
    <span className="inline-flex items-center gap-1 text-xs font-medium text-slate-600">
      <span className={`inline-block h-2 w-2 rounded-full ${confidenceColor(v)}`} />
      {value === null || value === undefined ? "low?" : `${pct}%`}
    </span>
  );
}
