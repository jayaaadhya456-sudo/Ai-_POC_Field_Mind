"""Create all tables (the simple, alembic-free path for the POC).

    python -m scripts.init_db

Idempotent — safe to run repeatedly. For production-style migrations use Alembic
(bug-prevention rule #12); this script is the fast local bring-up.
"""
from __future__ import annotations

from app import models  # noqa: F401  (registers all tables on Base.metadata)
from app.db import Base, engine


def main() -> None:
    Base.metadata.create_all(engine())
    print("Created all tables on", engine().url)


if __name__ == "__main__":
    main()
