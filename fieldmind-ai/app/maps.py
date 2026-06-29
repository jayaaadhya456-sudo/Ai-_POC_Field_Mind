"""Maps / traffic client (FR-11.1).

Uses the Google Maps Distance Matrix API when GOOGLE_MAPS_API_KEY is set; otherwise falls
back to the haversine + traffic-factor estimate in geo.py. Results are cached by rounded
(origin-cell, dest-cell) to control API cost (10-POC §8).
"""
from __future__ import annotations

from functools import lru_cache

import httpx

from .config import settings
from .geo import LatLng, traffic_label, travel_minutes


def _cell(lat: float, lng: float) -> tuple:
    return (round(lat, 3), round(lng, 3))  # ~110 m grid


@lru_cache(maxsize=4096)
def _google_eta(o: tuple, d: tuple) -> tuple[float, str] | None:
    try:
        r = httpx.get("https://maps.googleapis.com/maps/api/distancematrix/json", params={
            "origins": f"{o[0]},{o[1]}", "destinations": f"{d[0]},{d[1]}",
            "departure_time": "now", "key": settings.google_maps_api_key}, timeout=4.0)
        data = r.json()
        elem = data["rows"][0]["elements"][0]
        secs = elem.get("duration_in_traffic", elem["duration"])["value"]
        free = elem["duration"]["value"]
        factor = (secs / free) if free else 1.0
        return round(secs / 60.0, 1), traffic_label(factor)
    except Exception:
        return None


def eta(origin: LatLng, dest: LatLng, traffic_factor: float = 1.4) -> dict:
    """Travel time minutes + traffic label + provider."""
    if settings.maps_enabled:
        res = _google_eta(_cell(origin.lat, origin.lng), _cell(dest.lat, dest.lng))
        if res:
            return {"travel_min": res[0], "traffic": res[1], "provider": "google"}
    mins = travel_minutes(origin, dest, traffic_factor)
    return {"travel_min": mins, "traffic": traffic_label(traffic_factor), "provider": "haversine_estimate"}
