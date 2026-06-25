"""On-disk cache for live-demo LLM responses (docs/BUILD_PLAN M7, demo_runbook §1.3).

Keying extraction by a hash of (raw_text) lets the demo's curated work orders
return instantly and identically on stage, even in `anthropic` mode. Opt-in: the
agent calls `cached(key, compute)` only for the demo subset.
"""
from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Callable

_CACHE_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "llm_cache.json")


def _load() -> dict:
    try:
        with open(os.path.abspath(_CACHE_PATH), encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def _save(data: dict) -> None:
    with open(os.path.abspath(_CACHE_PATH), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def key_for(text: str) -> str:
    return hashlib.sha256(text.strip().lower().encode("utf-8")).hexdigest()[:16]


def cached(text: str, compute: Callable[[], dict]) -> dict:
    data = _load()
    k = key_for(text)
    if k in data:
        return data[k]
    value = compute()
    data[k] = value
    _save(data)
    return value
