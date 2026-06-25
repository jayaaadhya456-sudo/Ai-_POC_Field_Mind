"""Travel-time estimation (bug-prevention rule #6).

Haversine fallback is the default and works offline with zero spend. The Google
Distance Matrix path is optional (USE_GOOGLE_MAPS=true) and is Redis-cached for
1h; on any API error it falls back to haversine so the demo never hard-fails.

`eta_fn_factory(...)` returns a callable `(from_lat, from_lng, to_lat, to_lng) -> minutes`
so the optimizer can stay pure and the source of ETAs is swappable.
"""
from __future__ import annotations

import math
from collections.abc import Callable

AVG_SPEED_KMH = 32.0  # plausible urban field-service driving speed


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def haversine_eta(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Minutes of drive time over the great-circle distance + a small fixed setup."""
    km = haversine_km(lat1, lng1, lat2, lng2)
    return round((km / AVG_SPEED_KMH) * 60.0 + 4.0, 1)  # +4 min park/setup


def _google_eta(api_key: str, redis_client, lat1, lng1, lat2, lng2) -> float:
    import httpx

    key = f"maps:dm:{lat1:.4f},{lng1:.4f}:{lat2:.4f},{lng2:.4f}"
    if redis_client is not None:
        cached = redis_client.get(key)
        if cached:
            return float(cached)
    try:
        r = httpx.get(
            "https://maps.googleapis.com/maps/api/distancematrix/json",
            params={
                "origins": f"{lat1},{lng1}",
                "destinations": f"{lat2},{lng2}",
                "mode": "driving",
                "key": api_key,
            },
            timeout=8.0,
        )
        r.raise_for_status()
        secs = r.json()["rows"][0]["elements"][0]["duration"]["value"]
        mins = round(secs / 60.0, 1)
        if redis_client is not None:
            redis_client.setex(key, 3600, mins)
        return mins
    except Exception:
        # Quota / network / shape error -> haversine. The demo keeps moving.
        return haversine_eta(lat1, lng1, lat2, lng2)


def eta_fn_factory(use_google: bool, api_key: str = "", redis_client=None) -> Callable[..., float]:
    if use_google and api_key:
        return lambda a, b, c, d: _google_eta(api_key, redis_client, a, b, c, d)
    return haversine_eta
