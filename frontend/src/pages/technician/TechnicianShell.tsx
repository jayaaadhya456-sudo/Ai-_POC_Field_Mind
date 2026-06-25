import { Technicians } from "@/lib/api";
import { useQuery } from "@tanstack/react-query";
import { MapPin, Radio, UserCog } from "lucide-react";
import { Outlet } from "react-router-dom";
import { clearTechnician, selectedTechId, selectedTechName, setTechnician, useGpsPing } from "./useTechnician";

function TechPicker() {
  const { data = [], isLoading } = useQuery({ queryKey: ["techs"], queryFn: () => Technicians.list() });
  const withWork = data.filter((t) => t.current_load > 0);
  const list = withWork.length ? withWork : data;
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-slate-900 p-6 text-slate-100">
      <Radio className="mb-2 h-8 w-8 text-brand" />
      <div className="mb-1 text-lg font-bold">FieldMind Technician</div>
      <p className="mb-5 text-sm text-slate-400">Who are you signing in as?</p>
      {isLoading && <div className="text-slate-500">Loading…</div>}
      <div className="w-full max-w-sm space-y-2">
        {list.slice(0, 12).map((t) => (
          <button
            key={t.id}
            onClick={() => setTechnician(t.id, t.name)}
            className="flex w-full items-center justify-between rounded-xl bg-slate-800 px-4 py-3 text-left hover:bg-slate-700"
          >
            <div>
              <div className="text-sm font-medium">{t.name}</div>
              <div className="text-xs text-slate-400">{t.zone} · {t.current_load} active job(s)</div>
            </div>
            <UserCog className="h-4 w-4 text-slate-500" />
          </button>
        ))}
      </div>
    </div>
  );
}

export function TechnicianShell() {
  const techId = selectedTechId();
  const lastPing = useGpsPing(techId);
  if (!techId) return <TechPicker />;

  return (
    <div className="mx-auto flex min-h-screen max-w-md flex-col bg-slate-100">
      <header className="sticky top-0 z-10 flex items-center justify-between bg-brand px-4 py-3 text-white shadow">
        <div className="flex items-center gap-2">
          <Radio className="h-5 w-5" />
          <span className="font-semibold">FieldMind</span>
        </div>
        <button onClick={() => { clearTechnician(); location.reload(); }} className="flex items-center gap-1 text-xs opacity-90">
          <UserCog className="h-3.5 w-3.5" /> {selectedTechName()}
        </button>
      </header>
      <div className="flex items-center gap-1 bg-emerald-600/90 px-4 py-1 text-[11px] text-white">
        <MapPin className="h-3 w-3" /> GPS {lastPing ? `synced ${lastPing}` : "waiting for location…"}
      </div>
      <main className="flex-1 p-4">
        <Outlet />
      </main>
    </div>
  );
}
