"""Auth + RBAC (docs/02 §2.8).

Production path: users live in the `users` table with **bcrypt**-hashed
passwords; login verifies against the DB and issues a signed JWT. Demo path: when
`DEMO_MODE=true`, three well-known demo accounts work even before the DB is
seeded, and an opaque bearer (e.g. "Bearer demo") is accepted as a dispatcher so
Swagger / curl work without logging in. Roles: dispatcher | technician | admin.
"""
from __future__ import annotations

import time

import bcrypt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models
from app.config import settings

_ALGO = "HS256"

# Demo accounts (used as a fallback when DEMO_MODE and the user isn't in the DB).
DEMO_USERS: dict[str, tuple[str, str]] = {
    "demo@fieldmind.local": ("demo", "dispatcher"),
    "tech@fieldmind.local": ("demo", "technician"),
    "admin@fieldmind.local": ("demo", "admin"),
}

_bearer = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), password_hash.encode())
    except (ValueError, TypeError):
        return False


def authenticate(db: Session, email: str, password: str) -> dict | None:
    """Return {role, technician_id} on success, else None."""
    user = db.execute(
        select(models.User).where(models.User.email == email.lower(), models.User.active.is_(True))
    ).scalar_one_or_none()
    if user and verify_password(password, user.password_hash):
        return {"role": user.role, "technician_id": str(user.technician_id) if user.technician_id else None}
    # demo fallback (no DB user yet)
    if settings.demo_mode and email.lower() in DEMO_USERS:
        pw, role = DEMO_USERS[email.lower()]
        if pw == password:
            return {"role": role, "technician_id": None}
    return None


def create_token(email: str, role: str, technician_id: str | None = None) -> str:
    now = int(time.time())
    payload = {
        "sub": email, "role": role, "technician_id": technician_id,
        "iat": now, "exp": now + settings.jwt_expire_seconds,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=_ALGO)


def _decode(token: str) -> dict | None:
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[_ALGO])
    except jwt.PyJWTError:
        return None


def current_user(creds: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> dict:
    if creds is None or not creds.credentials:
        raise HTTPException(status_code=401, detail="Missing bearer token")
    claims = _decode(creds.credentials)
    if claims:
        return {
            "email": claims.get("sub"),
            "role": claims.get("role", "dispatcher"),
            "technician_id": claims.get("technician_id"),
        }
    if settings.demo_mode:
        return {"email": "demo@fieldmind.local", "role": "dispatcher", "technician_id": None}
    raise HTTPException(status_code=401, detail="Invalid token")


def require_roles(*roles: str):
    def _dep(user: dict = Depends(current_user)) -> dict:
        if roles and user.get("role") not in roles and user.get("role") != "admin":
            raise HTTPException(status_code=403, detail="Insufficient role")
        return user

    return _dep


def ensure_demo_users(db: Session) -> int:
    """Idempotently create the demo accounts in the DB (called by the seed)."""
    created = 0
    for email, (pw, role) in DEMO_USERS.items():
        exists = db.execute(select(models.User).where(models.User.email == email)).scalar_one_or_none()
        if not exists:
            db.add(models.User(email=email, password_hash=hash_password(pw), role=role))
            created += 1
    db.commit()
    return created
