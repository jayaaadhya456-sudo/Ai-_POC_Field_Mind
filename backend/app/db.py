"""SQLAlchemy engine / session / declarative base.

`engine()` is a function so test fixtures can call it lazily (and so a test run
can point at a different DATABASE_URL before the engine is built). `SessionLocal`
is a standard sessionmaker — `with SessionLocal() as db:` in workers and a
`get_db` generator dependency for FastAPI routes.
"""
from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

_engine: Engine | None = None
_SessionFactory: sessionmaker[Session] | None = None


class Base(DeclarativeBase):
    pass


def engine() -> Engine:
    global _engine
    if _engine is None:
        _engine = create_engine(
            settings.database_url,
            pool_pre_ping=True,
            future=True,
        )
    return _engine


def _factory() -> sessionmaker[Session]:
    global _SessionFactory
    if _SessionFactory is None:
        _SessionFactory = sessionmaker(
            bind=engine(), autoflush=False, expire_on_commit=False, future=True
        )
    return _SessionFactory


def SessionLocal() -> Session:  # noqa: N802 (kept PascalCase by convention)
    """Return a new Session. Use as `with SessionLocal() as db:`."""
    return _factory()()


def get_db() -> Iterator[Session]:
    """FastAPI dependency — yields a session and always closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
