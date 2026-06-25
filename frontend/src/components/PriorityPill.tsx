import { priority as pri } from "@/tokens/theme";

export function PriorityPill({ value }: { value: string | null | undefined }) {
  if (!value) return <span className="text-xs text-slate-400">—</span>;
  return (
    <span className={`inline-flex items-center rounded px-1.5 py-0.5 text-xs font-bold ${pri[value] ?? pri.P4}`}>
      {value}
    </span>
  );
}
