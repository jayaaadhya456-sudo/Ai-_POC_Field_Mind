"""Datetime normalization.

SQLite does not persist tzinfo, so `DateTime(timezone=True)` columns read back naive.
`aware()` coerces any value to timezone-aware UTC so comparisons with `now` are safe.
(Postgres returns aware values already, so this is a no-op there.)
"""
from __future__ import annotations

from datetime import datetime, timezone


def aware(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)
