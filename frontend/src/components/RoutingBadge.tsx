import { routing, statusColor } from "@/tokens/theme";

const LABELS: Record<string, string> = {
  auto_proceed: "auto",
  dispatcher_review: "review",
  human_triage: "triage",
};

export function RoutingBadge({ value, status }: { value?: string | null; status?: string }) {
  if (value && routing[value]) {
    return (
      <span className={`inline-flex items-center rounded px-1.5 py-0.5 text-xs font-medium ${routing[value]}`}>
        {LABELS[value] ?? value}
      </span>
    );
  }
  const cls = (status && statusColor[status]) ?? statusColor.received;
  return (
    <span className={`inline-flex items-center rounded px-1.5 py-0.5 text-xs font-medium ${cls}`}>
      {status ?? "received"}
    </span>
  );
}
