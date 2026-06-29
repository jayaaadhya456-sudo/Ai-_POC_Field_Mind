"""Geospatial helpers.

The design specifies PostgreSQL + PostGIS (geography Point,4326). For the zero-infra
SQLite POC we store lat/lng floats and compute distance in Python. The math here is the
same `ST_Distance`-style haversine; swapping to PostGIS later changes storage, not callers.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

EARTH_RADIUS_KM = 6371.0
# Average urban driving speed (km/h) used when the Maps API is not configured.
DEFAULT_CITY_SPEED_KMH = 26.0


@dataclass(frozen=True)
class LatLng:
    lat: float
    lng: float


def haversine_km(a: LatLng, b: LatLng) -> float:
    """Great-circle distance in kilometres."""
    dlat = math.radians(b.lat - a.lat)
    dlng = math.radians(b.lng - a.lng)
    lat1 = math.radians(a.lat)
    lat2 = math.radians(b.lat)
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlng / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(h))


def travel_minutes(a: LatLng, b: LatLng, traffic_factor: float = 1.0) -> float:
    """Heuristic travel time in minutes. Road distance ~ 1.3x straight-line; apply traffic.

    `traffic_factor` of 1.0 = free flow, 1.4 = moderate, 1.8 = heavy.
    """
    road_km = haversine_km(a, b) * 1.3
    minutes = (road_km / DEFAULT_CITY_SPEED_KMH) * 60.0 * traffic_factor
    return round(minutes, 1)


def traffic_label(factor: float) -> str:
    if factor >= 1.7:
        return "heavy"
    if factor >= 1.35:
        return "moderate"
    return "light"
