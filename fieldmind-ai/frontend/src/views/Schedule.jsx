import { useCallback, useEffect, useState } from "react";
import { get, fmtTime, prioClass, prioLabel } from "../api";

// Per-technician route Gantt (FR-4.3 / FR-8.4). Bars are positioned across the working day.
const DAY_START = 8, DAY_END = 20; // hours
const span = (DAY_END - DAY_START) * 60;

function pos(iso) {
  if (!iso) return 0;
  const d = new Date(iso);
  const mins = (d.getHours() - DAY_START) * 60 + d.getMinutes();
  return Math.max(0, Math.min(100, (mins / span) * 100));
}

export default function Schedule({ bump }) {
  const [rows, setRows] = useState([]);
  const load = useCallback(async () => {
    setRows((await get("/schedule/board")).technicians);
  }, []);
  useEffect(() => { load(); }, [load, bump]);

  return (
    <div className="panel h-full overflow-auto">
      <div className="flex justify-between items-center mb-3">
        <h2 className="text-base font-semibold">Technician schedule — sequenced routes</h2>
        <button className="btn-ghost btn-sm" onClick={load}>Refresh</button>
      </div>
      <div className="flex text-[10px] text-muted mb-1 pl-40">
        {Array.from({ length: DAY_END - DAY_START + 1 }, (_, i) => DAY_START + i).map((h) => (
          <div key={h} className="flex-1">{h}:00</div>
        ))}
      </div>
      {rows.length === 0 && <div className="text-muted text-sm">No assigned routes yet. Dispatch some jobs first.</div>}
      {rows.map((r) => (
        <div key={r.technician_id} className="flex items-center mb-2">
          <div className="w-40 shrink-0 text-sm truncate pr-2">{r.technician_name}
            <span className="text-muted text-xs"> · {r.zone}</span></div>
          <div className="relative flex-1 h-8 bg-panel2 rounded border border-line">
            {r.route.map((j) => {
              const left = pos(j.scheduled_start);
              const width = Math.max(2, ((new Date(j.scheduled_end) - new Date(j.scheduled_start)) / 60000 / span) * 100);
              return (
                <div key={j.work_order_id} title={`${j.wo_number} ${fmtTime(j.scheduled_start)}–${fmtTime(j.scheduled_end)}`}
                  className={`absolute top-1 h-6 rounded text-[10px] px-1 overflow-hidden whitespace-nowrap ${prioClass[j.priority]}`}
                  style={{ left: `${left}%`, width: `${width}%`, border: "1px solid #273354" }}>
                  #{j.seq} {j.wo_number}
                </div>
              );
            })}
          </div>
        </div>
      ))}
      <div className="text-muted text-xs mt-3">
        Each bar is a sequenced stop (nearest-neighbour route) with cumulative travel + on-site time.
        Priorities: <span className="pill p1_critical">P1</span> <span className="pill p2_high">P2</span>{" "}
        <span className="pill p3_normal">P3</span> <span className="pill p4_low">P4</span>
      </div>
    </div>
  );
}
