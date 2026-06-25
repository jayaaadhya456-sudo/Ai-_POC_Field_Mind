import { Check } from "lucide-react";

// Mirrors the assignment state machine: notified -> accepted -> en_route -> on_site -> completed.
const STEPS = [
  { key: "notified", label: "Notified" },
  { key: "accepted", label: "Accepted" },
  { key: "en_route", label: "En route" },
  { key: "on_site", label: "On site" },
  { key: "completed", label: "Done" },
];

export function StatusStepper({ state }: { state: string }) {
  const idx = STEPS.findIndex((s) => s.key === state);
  const active = state === "declined" || state === "cancelled" ? -1 : idx;
  return (
    <div className="flex items-center">
      {STEPS.map((s, i) => {
        const done = i < active;
        const current = i === active;
        return (
          <div key={s.key} className="flex flex-1 flex-col items-center">
            <div className="flex w-full items-center">
              {i > 0 && <div className={`h-0.5 flex-1 ${i <= active ? "bg-brand" : "bg-slate-200"}`} />}
              <div
                className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-xs font-bold ${
                  done ? "bg-brand text-white" : current ? "bg-brand text-white ring-4 ring-brand/20" : "bg-slate-200 text-slate-400"
                }`}
              >
                {done ? <Check className="h-4 w-4" /> : i + 1}
              </div>
              {i < STEPS.length - 1 && <div className={`h-0.5 flex-1 ${i < active ? "bg-brand" : "bg-slate-200"}`} />}
            </div>
            <span className={`mt-1 text-[10px] ${i <= active ? "text-brand" : "text-slate-400"}`}>{s.label}</span>
          </div>
        );
      })}
    </div>
  );
}
