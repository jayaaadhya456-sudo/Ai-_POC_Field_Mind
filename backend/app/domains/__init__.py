"""Domain-pack registry. `get_domain()` returns the pack selected by settings.domain.

Add a new industry by dropping a `<name>.py` exposing a `PACK: DomainPack` and
registering it here — no engine code changes.
"""
from __future__ import annotations

from app.config import settings
from app.domains import facilities, renewable, telecom
from app.domains.base import DomainPack, ExtractRule  # re-export

_REGISTRY: dict[str, DomainPack] = {
    "telecom": telecom.PACK,
    "renewable": renewable.PACK,
    "facilities": facilities.PACK,
}

# Runtime override (set by the in-app demo switcher). When None, the env-configured
# settings.domain is used. Process-local — a container restart resets it to the env.
_override: str | None = None


def set_active_domain(key: str | None) -> None:
    global _override
    _override = key if (key is None or key in _REGISTRY) else _override


def get_domain(key: str | None = None) -> DomainPack:
    """The active domain pack. Precedence: explicit key > runtime override > env > telecom."""
    return _REGISTRY.get(key or _override or settings.domain, telecom.PACK)


def available_domains() -> list[str]:
    return list(_REGISTRY)


__all__ = [
    "DomainPack", "ExtractRule", "get_domain", "available_domains", "set_active_domain",
]
