// Active domain pack branding/labels, fetched once from GET /api/v1/config.
// Components call useConfig() to render domain-correct names, zone labels, KPI
// labels and the impact-section title. A fallback keeps the UI rendering before
// the request resolves (and if the endpoint is unavailable).
import { Config, type AppConfig } from "@/lib/api";
import { useQuery } from "@tanstack/react-query";

const FALLBACK: AppConfig = {
  domain: "telecom",
  brand: {
    name: "FieldMind",
    tagline: "AI Dispatch",
    domain_label: "Telecom",
    zone_label: "Zone",
    impact_title: "Network impact",
    kpi_label: "Truck-roll savings",
    asset_word: "network",
  },
  zones: [],
  domains: [],
};

export function useConfig(): AppConfig {
  const { data } = useQuery({
    queryKey: ["app-config"],
    queryFn: Config.get,
    staleTime: Infinity,
  });
  return data ?? FALLBACK;
}
