// Typed API client for the FieldMind backend.
//
// The backend's /openapi.json is the contract; in the full build you regenerate
// this with `npm run gen:api`. For the POC we keep a hand-written typed client so
// the app runs without a codegen step — the types below mirror docs/04 §7.
import axios from "axios";

const api = axios.create({ baseURL: import.meta.env.VITE_API_BASE ?? "" });

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("token") || "demo";
  config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// ---------------------------------------------------------------------------
// Types (mirror the Pydantic contracts)
// ---------------------------------------------------------------------------
export interface QueueItem {
  id: string;
  created_at: string;
  zone: string;
  customer_name: string;
  customer_tier: string;
  source_channel: string;
  status: string;
  routing_decision: string | null;
  overall_confidence: number | null;
  issue_type: string | null;
  priority: string | null;
  sla_restore_mins: number | null;
  parent_incident_id: string | null;
}

export interface Understanding {
  issue_type: { value: string; taxonomy_id: string; confidence: number };
  root_cause_candidates: { value: string; confidence: number }[];
  priority: { value: string; confidence: number; drivers: string[] };
  sla_target: { response_mins: number; restore_mins: number };
  required_skills: { code: string; confidence: number }[];
  est_duration_min: { value: number; range: number[]; confidence: number };
  spare_parts: { code: string; confidence: number }[];
  network_impact: {
    estimated_customers_affected: number;
    enterprise_customers: number;
    tower_backhaul_impacted: boolean;
    revenue_risk: string;
  };
  impact?: {
    headline: string;
    severity: "low" | "medium" | "high";
    factors: { label: string; value: string }[];
  };
  repeat_failure_probability: number;
  dispatch_readiness: { score: number; blockers: string[] };
  flags: string[];
}

export interface UnderstandingResponse {
  work_order_id: string;
  source_channel: string;
  language_detected: string | null;
  understanding: Understanding;
  overall_confidence: number;
  routing_decision: string;
}

export interface WorkOrderDetail {
  id: string;
  site: { address: string; zone: string; lat: number; lng: number } | null;
  customer: { name: string; tier: string } | null;
  source_channel: string;
  raw_text: string;
  language: string | null;
  status: string;
  understanding: Understanding | null;
  overall_confidence: number | null;
  routing_decision: string | null;
  parent_incident_id: string | null;
  created_at: string;
}

export interface SubScores {
  travel_eta: number;
  sla_risk_margin: number;
  network_criticality: number;
  workload_balance: number;
  performance_tech_ftf: number;
  skill_proficiency: number;
}

export interface Recommendation {
  rank: number;
  technician_id: string;
  technician_name: string;
  dispatch_score: number;
  eta_mins: number;
  expected_sla: string;
  sub_scores: SubScores;
  reason: string;
}

export interface DispatchRecommendation {
  work_order_id: string;
  weight_profile: string;
  eligible_count: number;
  candidate_count: number;
  recommendations: Recommendation[];
  confidence: number;
  infeasible_reason: string | null;
}

export interface RescheduleOption {
  index: number;
  label: string;
  assignments_changed: number;
  travel_saved_mins: number;
  sla_improvement: string;
  confidence: number;
  reason: string;
}

export interface ScheduleRow {
  technician_id: string;
  technician_name: string;
  zone: string;
  jobs: {
    assignment_id: string;
    work_order_id: string;
    state: string;
    priority: string | null;
    issue_type: string | null;
    site_address: string;
    scheduled_start: string | null;
    scheduled_end: string | null;
    eta_mins: number | null;
  }[];
}

export interface Incident {
  parent_id: string;
  zone: string | null;
  tickets: number;
  alarm_count: number;
  major: boolean;
  latest: string | null;
}

export interface Metrics {
  kpis: Record<string, { before: number; after: number }>;
  truck_roll_cost_saved_eur_month: number;
  totals: { completed: number; assignments: number; outcomes: number };
  recent_decisions: {
    id: string;
    agent: string;
    action: string;
    work_order_id: string | null;
    created_at: string;
    chosen: any;
    scores: any;
  }[];
}

export interface TechAssignment {
  assignment_id: string;
  state: string;
  work_order_id: string;
  issue_type: string | null;
  priority: string | null;
  site_address: string;
  zone: string;
  customer_name: string;
  eta_mins: number | null;
  reason: string | null;
  required_skills: string[];
  spare_parts: string[];
  scheduled_start: string | null;
}

// ---------------------------------------------------------------------------
// Endpoints
// ---------------------------------------------------------------------------
export interface AppConfig {
  domain: string;
  brand: {
    name: string;
    tagline: string;
    domain_label: string;
    zone_label: string;
    impact_title: string;
    kpi_label: string;
    asset_word: string;
  };
  zones: string[];
  domains: { key: string; label: string }[];
}

export const Config = {
  get: () => api.get<AppConfig>("/api/v1/config").then((r) => r.data),
};

export const Auth = {
  login: (email: string, password: string) =>
    api.post<{ access_token: string; role: string; expires_in: number }>("/api/v1/auth/login", { email, password }),
};

export const WorkOrders = {
  list: (params?: { status?: string; zone?: string }) =>
    api.get<QueueItem[]>("/api/v1/work-orders", { params }).then((r) => r.data),
  get: (id: string) => api.get<WorkOrderDetail>(`/api/v1/work-orders/${id}`).then((r) => r.data),
  understand: (id: string, force = false) =>
    api.post<UnderstandingResponse>(`/api/v1/work-orders/${id}/understand`, null, { params: { force } }).then((r) => r.data),
  dispatch: (id: string, weight_profile = "default") =>
    api.post<DispatchRecommendation>(`/api/v1/work-orders/${id}/dispatch`, { weight_profile }).then((r) => r.data),
  create: (site_id: string, source_channel: string, raw_text: string) =>
    api.post<{ work_order_id: string; status: string }>("/api/v1/work-orders", { site_id, source_channel, raw_text }).then((r) => r.data),
};

export interface StatusUpdateResponse {
  state: string;
  disruption_event_id?: string;
  reassigned_to?: { id: string; name: string };
  new_assignment_id?: string;
}

export const Assignments = {
  create: (work_order_id: string, technician_id: string, is_override = false) =>
    api.post<{ assignment_id: string; state: string }>("/api/v1/assignments", { work_order_id, technician_id, is_override }),
  setStatus: (id: string, to_state: string, reason?: string) =>
    api.patch<StatusUpdateResponse>(`/api/v1/assignments/${id}/status`, { to_state, reason }).then((r) => r.data),
};

export const Reschedule = {
  fromEvent: (event_id: string) =>
    api.post<{ run_id: string; event_id: string; options: RescheduleOption[] }>("/api/v1/reschedule", { event_id }).then((r) => r.data),
  apply: (run_id: string, option_index: number) =>
    api.post(`/api/v1/reschedule/${run_id}/apply`, { option_index }).then((r) => r.data),
};

export const Events = {
  disruption: (type: string, work_order_id?: string, impact_level = "high") =>
    api.post<{ event_id: string }>("/api/v1/events/disruption", { type, work_order_id, impact_level }).then((r) => r.data),
};

export const Schedule = {
  get: (zone?: string) => api.get<ScheduleRow[]>("/api/v1/schedule", { params: { zone } }).then((r) => r.data),
};

export const Incidents = {
  list: () => api.get<Incident[]>("/api/v1/incidents").then((r) => r.data),
};

export const Dashboard = {
  metrics: () => api.get<Metrics>("/api/v1/dashboard/metrics").then((r) => r.data),
};

export interface TechnicianSummary {
  id: string;
  name: string;
  zone: string;
  active: boolean;
  skills: string[];
  current_load: number;
  ftf_rate: number;
  home_lat: number;
  home_lng: number;
}

export const Technicians = {
  list: (zone?: string) => api.get<TechnicianSummary[]>("/api/v1/technicians", { params: { zone } }).then((r) => r.data),
  myAssignments: () => api.get<TechAssignment[]>("/api/v1/technicians/me/assignments").then((r) => r.data),
  assignments: (techId: string) => api.get<TechAssignment[]>(`/api/v1/technicians/${techId}/assignments`).then((r) => r.data),
  reportLocation: (techId: string, lat: number, lng: number) =>
    api.post(`/api/v1/technicians/${techId}/location`, { lat, lng }).then((r) => r.data),
};

export const Outcomes = {
  create: (assignment_id: string, first_time_fix: boolean, customer_rating: number, actual_duration_mins?: number) =>
    api.post("/api/v1/outcomes", { assignment_id, first_time_fix, customer_rating, actual_duration_mins }).then((r) => r.data),
};

export const Demo = {
  injectMassOutage: () => api.post("/api/v1/demo/inject-mass-outage").then((r) => r.data),
  injectEmergency: () => api.post<{ work_order_id: string; event_id: string; zone: string }>("/api/v1/demo/inject-emergency").then((r) => r.data),
  switchDomain: (domain: string) => api.post<{ domain: string }>("/api/v1/demo/switch-domain", { domain }).then((r) => r.data),
};

export default api;
