"""Auth + RBAC (FR-12.3, NFR-Sec1).

A minimal, dependency-free HMAC-signed token (JWT-shaped) with per-persona scopes. Enforcement
is OFF by default (AUTH_ENABLED=false) so the demo stays one-command; flip it on to require
`Authorization: Bearer <token>` with the right scope. Swap for real OIDC/Keycloak in production.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time

from fastapi import Header, HTTPException

from .config import settings

# Persona -> scopes (RBAC). Mirrors 06-API §10 scope names.
ROLE_SCOPES = {
    "admin": {"admin:config", "dispatch:write", "dispatch:read", "ai:invoke", "customer:read",
              "tech:write", "analytics:read"},
    "dispatcher": {"dispatch:write", "dispatch:read", "ai:invoke", "customer:read", "analytics:read"},
    "manager": {"dispatch:read", "analytics:read", "ai:invoke", "customer:read"},
    "technician": {"tech:write", "dispatch:read"},
    "customer": {"customer:read"},
}

# Demo accounts (password is the same for all in the POC).
DEMO_USERS = {
    "admin": "admin", "marcus": "dispatcher", "elena": "manager",
    "dave": "technician", "priya": "customer",
}
DEMO_PASSWORD = "demo"


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _unb64(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def create_token(username: str, role: str, ttl_sec: int = 8 * 3600) -> str:
    header = _b64(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    payload = _b64(json.dumps({"sub": username, "role": role,
                               "scopes": sorted(ROLE_SCOPES.get(role, set())),
                               "exp": int(time.time()) + ttl_sec}).encode())
    signing_input = f"{header}.{payload}".encode()
    sig = hmac.new(settings.jwt_secret.encode(), signing_input, hashlib.sha256).digest()
    return f"{header}.{payload}.{_b64(sig)}"


def decode_token(token: str) -> dict:
    try:
        header, payload, sig = token.split(".")
        expected = hmac.new(settings.jwt_secret.encode(), f"{header}.{payload}".encode(),
                            hashlib.sha256).digest()
        if not hmac.compare_digest(_unb64(sig), expected):
            raise ValueError("bad signature")
        data = json.loads(_unb64(payload))
        if data.get("exp", 0) < time.time():
            raise ValueError("token expired")
        return data
    except Exception as e:
        raise HTTPException(401, f"invalid token: {e}")


def authenticate(username: str, password: str) -> str:
    role = DEMO_USERS.get(username)
    if not role or password != DEMO_PASSWORD:
        raise HTTPException(401, "invalid credentials")
    return create_token(username, role)


def require(*scopes: str):
    """FastAPI dependency factory enforcing scopes (no-op when AUTH_ENABLED is false)."""
    def _dep(authorization: str | None = Header(default=None)) -> dict:
        if not settings.auth_enabled:
            return {"sub": "demo", "role": "admin", "scopes": list(ROLE_SCOPES["admin"])}
        if not authorization or not authorization.lower().startswith("bearer "):
            raise HTTPException(401, "missing bearer token")
        principal = decode_token(authorization.split(" ", 1)[1])
        have = set(principal.get("scopes", []))
        if scopes and not have.issuperset(scopes):
            raise HTTPException(403, f"insufficient scope; need {list(scopes)}")
        return principal
    return _dep
