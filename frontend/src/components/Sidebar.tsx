import { email, logout, role } from "@/lib/auth";
import { useConfig } from "@/lib/useConfig";
import { AlertTriangle, BarChart3, CalendarRange, Inbox, LogOut, Radio } from "lucide-react";
import { NavLink, useNavigate } from "react-router-dom";

const NAV = [
  { to: "/queue", label: "Queue", icon: Inbox },
  { to: "/schedule", label: "Schedule", icon: CalendarRange },
  { to: "/incidents", label: "Incidents", icon: AlertTriangle },
  { to: "/metrics", label: "Metrics", icon: BarChart3 },
];

export function Sidebar() {
  const nav = useNavigate();
  const { brand } = useConfig();
  return (
    <aside className="flex w-56 shrink-0 flex-col border-r border-slate-200 bg-white">
      <div className="flex items-center gap-2 border-b border-slate-200 px-4 py-4">
        <Radio className="h-6 w-6 text-brand" />
        <div>
          <div className="text-sm font-bold leading-tight text-slate-800">{brand.name}</div>
          <div className="text-[11px] leading-tight text-slate-400">{brand.tagline}</div>
        </div>
      </div>
      <nav className="flex-1 space-y-1 p-2">
        {NAV.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              `flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium ${
                isActive ? "bg-brand/10 text-brand" : "text-slate-600 hover:bg-slate-100"
              }`
            }
          >
            <Icon className="h-4 w-4" />
            {label}
          </NavLink>
        ))}
      </nav>
      <div className="border-t border-slate-200 p-3 text-xs text-slate-500">
        <div className="font-medium text-slate-700">{email() ?? "demo@fieldmind.local"}</div>
        <div className="mb-2 capitalize">{role() ?? "dispatcher"}</div>
        <button
          onClick={() => {
            logout();
            nav("/login");
          }}
          className="flex items-center gap-1 text-slate-500 hover:text-rose-600"
        >
          <LogOut className="h-3 w-3" /> Sign out
        </button>
      </div>
    </aside>
  );
}
