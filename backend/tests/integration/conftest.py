"""Integration-test fixtures (docs/testing §4.1).

These need a real Postgres. They skip cleanly when one isn't reachable so the
unit + bug-guard layers still run on a bare machine. Point at a *test* database
(fieldmind_test) so a run never touches demo data.
"""
from __future__ import annotations

import os

import pytest

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://fieldmind:change-me@localhost:5432/fieldmind_test",
)
os.environ.setdefault("LLM_MODE", "stub")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/9")
os.environ.setdefault("DEMO_MODE", "true")


def _db_available() -> bool:
    try:
        from sqlalchemy import text

        from app.db import engine

        with engine().connect() as c:
            c.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not _db_available(), reason="Postgres not available")


@pytest.fixture(scope="session", autouse=True)
def _setup_database():
    if not _db_available():
        pytest.skip("Postgres not available")
    from app import models  # noqa: F401
    from app.db import Base, engine

    Base.metadata.drop_all(engine())
    Base.metadata.create_all(engine())
    yield


@pytest.fixture(autouse=True)
def _truncate_between_tests():
    if not _db_available():
        return
    from sqlalchemy import text

    from app.db import Base, engine

    with engine().connect() as c:
        for t in reversed(Base.metadata.sorted_tables):
            c.execute(text(f'TRUNCATE TABLE "{t.name}" CASCADE'))
        c.commit()
    yield
