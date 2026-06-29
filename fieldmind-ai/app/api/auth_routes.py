"""Auth endpoints (FR-12.3). Login returns a scoped token; /me echoes the principal.
Demo accounts: admin, marcus(dispatcher), elena(manager), dave(technician), priya(customer);
password `demo`. Enforcement is active only when AUTH_ENABLED=true."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from .. import auth
from ..config import settings

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


class LoginRequest(BaseModel):
    username: str
    password: str


@router.post("/login")
def login(body: LoginRequest):
    token = auth.authenticate(body.username, body.password)
    principal = auth.decode_token(token)
    return {"access_token": token, "token_type": "bearer", "role": principal["role"],
            "scopes": principal["scopes"]}


@router.get("/me")
def me(principal: dict = Depends(auth.require())):
    return principal


@router.get("/status")
def status():
    return {"auth_enabled": settings.auth_enabled, "roles": list(auth.ROLE_SCOPES.keys()),
            "demo_users": auth.DEMO_USERS, "demo_password": auth.DEMO_PASSWORD}
