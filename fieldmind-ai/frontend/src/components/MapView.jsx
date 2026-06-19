import { useEffect, useRef } from "react";
import maplibregl from "maplibre-gl";

// Mapbox-GL-compatible map (MapLibre GL engine). Tokenless OpenStreetMap raster tiles by
// default; set VITE_MAPBOX_TOKEN to use Mapbox streets style instead.
const TOKEN = import.meta.env.VITE_MAPBOX_TOKEN;
const OSM_STYLE = {
  version: 8,
  sources: {
    osm: {
      type: "raster",
      tiles: ["https://a.tile.openstreetmap.org/{z}/{x}/{y}.png"],
      tileSize: 256,
      attribution: "© OpenStreetMap",
    },
  },
  layers: [{ id: "osm", type: "raster", source: "osm" }],
};

function styleSpec() {
  if (TOKEN) {
    maplibregl.accessToken = TOKEN;
    return `https://api.mapbox.com/styles/v1/mapbox/dark-v11?access_token=${TOKEN}`;
  }
  return OSM_STYLE;
}

function dot(color) {
  const e = document.createElement("div");
  e.className = "marker-dot";
  e.style.background = color;
  return e;
}
function diamond(color) {
  const e = document.createElement("div");
  e.className = "marker-job";
  e.style.background = color;
  return e;
}

export default function MapView({ techs = [], jobs = [], selectedId, route, center, className }) {
  const ref = useRef(null);
  const mapRef = useRef(null);
  const markersRef = useRef([]);
  const routeAdded = useRef(false);

  useEffect(() => {
    if (mapRef.current) return;
    const map = new maplibregl.Map({
      container: ref.current,
      style: styleSpec(),
      center: center || [77.5946, 12.9716],
      zoom: 11,
      attributionControl: false,
    });
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
    mapRef.current = map;
    return () => { map.remove(); mapRef.current = null; };
  }, []);

  // markers
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    const paint = () => {
      markersRef.current.forEach((m) => m.remove());
      markersRef.current = [];
      const pts = [];
      techs.forEach((t) => {
        if (!t.location) return;
        const busy = (t.load_pct || 0) > 0.7;
        const mk = new maplibregl.Marker({ element: dot(busy ? "#ff5d6c" : "#28c98b") })
          .setLngLat([t.location.lng, t.location.lat])
          .setPopup(new maplibregl.Popup({ offset: 12 }).setText(`${t.name} · load ${Math.round((t.load_pct||0)*100)}%`))
          .addTo(map);
        markersRef.current.push(mk);
        pts.push([t.location.lng, t.location.lat]);
      });
      jobs.forEach((j) => {
        if (!j.location) return;
        const sel = j.work_order_id === selectedId;
        const mk = new maplibregl.Marker({ element: diamond(sel ? "#ffb020" : "#4f8cff") })
          .setLngLat([j.location.lng, j.location.lat])
          .setPopup(new maplibregl.Popup({ offset: 12 }).setText(`${j.wo_number} · ${j.priority}`))
          .addTo(map);
        markersRef.current.push(mk);
        pts.push([j.location.lng, j.location.lat]);
      });
      if (pts.length > 1 && !route) {
        const lons = pts.map((p) => p[0]), lats = pts.map((p) => p[1]);
        try {
          map.fitBounds([[Math.min(...lons), Math.min(...lats)], [Math.max(...lons), Math.max(...lats)]],
            { padding: 40, maxZoom: 13, duration: 400 });
        } catch {}
      }
    };
    if (map.isStyleLoaded()) paint();
    else map.once("load", paint);
  }, [techs, jobs, selectedId]);

  // tracking route (tech -> destination)
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !route) return;
    const draw = () => {
      const data = { type: "Feature", geometry: { type: "LineString",
        coordinates: [[route.from.lng, route.from.lat], [route.to.lng, route.to.lat]] } };
      if (map.getSource("route")) map.getSource("route").setData(data);
      else {
        map.addSource("route", { type: "geojson", data });
        map.addLayer({ id: "route", type: "line", source: "route",
          paint: { "line-color": "#4f8cff", "line-width": 3, "line-dasharray": [2, 1] } });
        routeAdded.current = true;
      }
      try {
        map.fitBounds([[Math.min(route.from.lng, route.to.lng), Math.min(route.from.lat, route.to.lat)],
          [Math.max(route.from.lng, route.to.lng), Math.max(route.from.lat, route.to.lat)]],
          { padding: 60, maxZoom: 14, duration: 400 });
      } catch {}
    };
    if (map.isStyleLoaded()) draw();
    else map.once("load", draw);
  }, [route]);

  return <div ref={ref} className={className || "w-full h-full rounded-xl overflow-hidden"} />;
}
