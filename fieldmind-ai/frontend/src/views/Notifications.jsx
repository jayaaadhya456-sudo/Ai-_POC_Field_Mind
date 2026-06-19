import { useCallback, useEffect, useState } from "react";
import { get, fmtTime } from "../api";

const CH_ICON = { sms: "💬", email: "✉️", whatsapp: "🟢", app: "📱", push: "🔔" };
const KIND_COLOR = {
  confirmation: "text-good", eta: "text-accent", delay: "text-warn",
  emergency: "text-bad", feedback: "text-muted", info: "text-muted",
};

export default function Notifications({ bump, events }) {
  const [items, setItems] = useState([]);
  const load = useCallback(async () => { setItems((await get("/notifications")).items); }, []);
  useEffect(() => { load(); }, [load, bump]);
  // merge live notification events without a refetch
  useEffect(() => {
    const live = events.filter((e) => e.channel === "notifications").map((e) => e.data);
    if (live.length) setItems((prev) => {
      const ids = new Set(prev.map((p) => p.id));
      return [...live.filter((l) => !ids.has(l.id)), ...prev].slice(0, 60);
    });
  }, [events]);

  return (
    <div className="panel h-full overflow-auto">
      <div className="flex justify-between items-center mb-3">
        <h2 className="text-base font-semibold">Notifications — simulated multi-channel delivery</h2>
        <button className="btn-ghost btn-sm" onClick={load}>Refresh</button>
      </div>
      <div className="text-muted text-xs mb-3">
        Customer/technician/manager messages are AI-written and "delivered" over SMS / email / app /
        WhatsApp (swap the stub for Twilio/SendGrid to make them real).
      </div>
      {items.length === 0 && <div className="text-muted text-sm">No messages yet — dispatch a job or fire a disruption.</div>}
      <div className="space-y-2">
        {items.map((n) => (
          <div key={n.id} className="card flex gap-3 items-start">
            <div className="text-xl">{CH_ICON[n.channel] || "📨"}</div>
            <div className="flex-1">
              <div className="flex justify-between text-xs text-muted">
                <span>{n.recipient_name || n.recipient_type} · <span className="uppercase">{n.channel}</span>
                  {" "}· <span className={KIND_COLOR[n.kind] || ""}>{n.kind}</span></span>
                <span>{fmtTime(n.at)}</span>
              </div>
              <div className="text-sm mt-1">{n.body}</div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
