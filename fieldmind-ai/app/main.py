"""FastAPI application entrypoint (modular monolith — 10-POC §2 note).

Mounts the per-persona routers, a WebSocket fan-out, the static web console, and
auto-seeds an empty database so `uvicorn app.main:app` is genuinely one command.
"""
from __future__ import annotations

import asyncio
import contextlib
from pathlib import Path

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from . import __version__
from .ai import agent
from .api import (
    admin,
    ai_routes,
    analytics,
    auth_routes,
    customer,
    dispatcher,
    extra,
    technician,
)
from .config import settings
from .db import SessionLocal, init_db
from .realtime import hub
from .storage import STORAGE_DIR

WEB_DIR = Path(__file__).resolve().parent.parent / "web"
DIST_DIR = Path(__file__).resolve().parent.parent / "frontend" / "dist"


@contextlib.asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    # auto-seed an empty DB so the demo works on first boot
    db = SessionLocal()
    try:
        from . import models as m
        if db.query(m.Technician).count() == 0:
            from .seed import seed_all
            seed_all(db, settings.demo_vertical)
    finally:
        db.close()
    yield


app = FastAPI(title="FieldMind AI — POC", version=__version__, lifespan=lifespan,
              description="AI-powered field service optimization & intelligent dispatch (POC).")

for r in (auth_routes.router, customer.router, dispatcher.router, technician.router,
          ai_routes.router, analytics.router, admin.router, extra.router):
    app.include_router(r)


@app.exception_handler(Exception)
async def problem_handler(request: Request, exc: Exception):  # RFC-7807-ish
    from fastapi import HTTPException
    if isinstance(exc, HTTPException):
        return JSONResponse(status_code=exc.status_code, content={
            "type": "about:blank", "title": "Request error", "status": exc.status_code,
            "detail": exc.detail, "instance": str(request.url.path)})
    return JSONResponse(status_code=500, content={
        "type": "https://fieldmind.ai/errors/internal", "title": "Internal error",
        "status": 500, "detail": str(exc), "instance": str(request.url.path)})


@app.get("/health")
def health():
    return {"status": "ok", "version": __version__, "agent_mode": agent.agent_mode(),
            "vertical": settings.demo_vertical, "city": settings.demo_city,
            "llm": settings.llm_enabled, "maps": settings.maps_enabled}


@app.websocket("/ws")
async def ws(websocket: WebSocket):
    await websocket.accept()
    q = await hub.subscribe()
    try:
        while True:
            evt = await q.get()
            await websocket.send_text(hub.serialize(evt))
    except (WebSocketDisconnect, asyncio.CancelledError):
        pass
    finally:
        hub.unsubscribe(q)


@app.get("/")
def root():
    return RedirectResponse(url="/app/")


# Object store (photos, signatures, reports)
STORAGE_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/files", StaticFiles(directory=str(STORAGE_DIR)), name="files")

# Console: prefer the built React app (frontend/dist); fall back to the zero-build console.
if DIST_DIR.exists():
    app.mount("/app", StaticFiles(directory=str(DIST_DIR), html=True), name="app")
    app.mount("/legacy", StaticFiles(directory=str(WEB_DIR), html=True), name="legacy")
elif WEB_DIR.exists():
    app.mount("/app", StaticFiles(directory=str(WEB_DIR), html=True), name="web")
