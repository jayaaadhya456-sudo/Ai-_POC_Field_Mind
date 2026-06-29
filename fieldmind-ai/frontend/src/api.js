// Thin API client + helpers. Same-origin in production (served by FastAPI), proxied in dev.
const BASE = "/api/v1";

export async function api(path, { method = "GET", body, form } = {}) {
  const opts = { method, headers: {} };
  if (form) opts.body = form;
  else if (body !== undefined) { opts.headers["Content-Type"] = "application/json"; opts.body = JSON.stringify(body); }
  const r = await fetch(BASE + path, opts);
  if (!r.ok) throw await r.json().catch(() => ({ detail: r.statusText }));
  return r.json();
}
export const get = (p) => api(p);
export const post = (p, body) => api(p, { method: "POST", body });

export const pct = (x) => Math.round((x || 0) * 100) + "%";
export const fmtTime = (iso) =>
  iso ? new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) : "—";
export const prioLabel = (p) => (p || "").replace("p", "P").replace("_", " ");
export const prioClass = {
  p1_critical: "bg-bad/20 text-bad",
  p2_high: "bg-warn/20 text-warn",
  p3_normal: "bg-accent/20 text-accent",
  p4_low: "bg-muted/20 text-muted",
};
