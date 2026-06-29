import { useEffect } from "react";
import { Navigate, Outlet, Route, Routes } from "react-router-dom";
import { Sidebar } from "./components/Sidebar";
import { ToastProvider } from "./components/Toast";
import { isAuthed } from "./lib/auth";
import { useConfig } from "./lib/useConfig";
import { DispatchConsolePage } from "./pages/dispatcher/DispatchConsolePage";
import { IncidentsPage } from "./pages/dispatcher/IncidentsPage";
import { LoginPage } from "./pages/dispatcher/LoginPage";
import { MetricsPage } from "./pages/dispatcher/MetricsPage";
import { QueuePage } from "./pages/dispatcher/QueuePage";
import { ScheduleBoardPage } from "./pages/dispatcher/ScheduleBoardPage";
import { UnderstandingConsolePage } from "./pages/dispatcher/UnderstandingConsolePage";
import { TechnicianHomePage } from "./pages/technician/HomePage";
import { TechnicianJobDetailPage } from "./pages/technician/JobDetailPage";
import { TechnicianShell } from "./pages/technician/TechnicianShell";

function DispatcherShell() {
  if (!isAuthed()) return <Navigate to="/login" replace />;
  return (
    <div className="flex h-screen overflow-hidden">
      <Sidebar />
      <main className="flex-1 overflow-y-auto bg-slate-100">
        <Outlet />
      </main>
    </div>
  );
}

export default function App() {
  const { brand } = useConfig();
  useEffect(() => {
    document.title = `${brand.name} — ${brand.tagline}`;
  }, [brand.name, brand.tagline]);
  return (
    <ToastProvider>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/" element={<DispatcherShell />}>
          <Route index element={<Navigate to="/queue" replace />} />
          <Route path="queue" element={<QueuePage />} />
          <Route path="queue/:id" element={<UnderstandingConsolePage />} />
          <Route path="dispatch/:id" element={<DispatchConsolePage />} />
          <Route path="schedule" element={<ScheduleBoardPage />} />
          <Route path="incidents" element={<IncidentsPage />} />
          <Route path="metrics" element={<MetricsPage />} />
        </Route>
        {/* Technician PWA */}
        <Route path="/t" element={<TechnicianShell />}>
          <Route index element={<TechnicianHomePage />} />
          <Route path="job/:id" element={<TechnicianJobDetailPage />} />
        </Route>
        <Route path="*" element={<Navigate to="/queue" replace />} />
      </Routes>
    </ToastProvider>
  );
}
