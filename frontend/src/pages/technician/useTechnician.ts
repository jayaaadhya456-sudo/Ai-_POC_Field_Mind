import { Technicians } from "@/lib/api";
import { useEffect, useState } from "react";

const KEY = "fm.techId";
const NAME = "fm.techName";
const GPS = "fm.gpsEnabled";

export function selectedTechId(): string | null {
  return localStorage.getItem(KEY);
}
export function selectedTechName(): string | null {
  return localStorage.getItem(NAME);
}
export function setTechnician(id: string, name: string) {
  localStorage.setItem(KEY, id);
  localStorage.setItem(NAME, name);
}
export function clearTechnician() {
  localStorage.removeItem(KEY);
  localStorage.removeItem(NAME);
}

// GPS sharing is OPT-IN (default off) so simply opening the app never overwrites
// the seeded technician positions with the browser's real location.
export function gpsEnabled(): boolean {
  return localStorage.getItem(GPS) === "1";
}
export function setGpsEnabled(on: boolean) {
  localStorage.setItem(GPS, on ? "1" : "0");
}

// Report GPS to the backend on a timer (feeds the disruption detector).
// Only runs when the technician has explicitly enabled location sharing.
export function useGpsPing(techId: string | null, enabled: boolean, intervalMs = 30000) {
  const [last, setLast] = useState<string | null>(null);
  useEffect(() => {
    if (!enabled || !techId || !("geolocation" in navigator)) return;
    let timer: number;
    const ping = () => {
      navigator.geolocation.getCurrentPosition(
        (pos) => {
          Technicians.reportLocation(techId, pos.coords.latitude, pos.coords.longitude).catch(() => {});
          setLast(new Date().toLocaleTimeString());
        },
        () => {}, // permission denied / unavailable — silently skip
        { enableHighAccuracy: false, maximumAge: 60000, timeout: 8000 }
      );
    };
    ping();
    timer = window.setInterval(ping, intervalMs);
    return () => window.clearInterval(timer);
  }, [techId, enabled, intervalMs]);
  return last;
}
