"""
database.py – Database engine, session factory, and health-check helper.

Supports:
  - SQLite  (default, file-based, no extra setup)
  - PostgreSQL  (set DATABASE_URL to postgresql://... in .env)

Usage
-----
Inject `get_db` as a FastAPI dependency to obtain a SQLAlchemy session:

    @app.get("/example")
    def example(db: Session = Depends(get_db)):
        return db.query(Student).all()
"""

import os
from collections.abc import Generator
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from models import Base

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

DATABASE_URL: str = os.getenv(
    "DATABASE_URL",
    "sqlite:///./data/students.db",
)

# SQLite requires check_same_thread=False so the session can be used across
# the request/response lifecycle (FastAPI may switch threads internally).
# This flag is harmless – and ignored – for PostgreSQL.
connect_args: dict = {}
if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

# ---------------------------------------------------------------------------
# Engine & session factory
# ---------------------------------------------------------------------------

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    # Pool settings that work for both SQLite and PostgreSQL:
    pool_pre_ping=True,   # test connections before handing them out
    echo=False,           # set True to log all SQL statements (debug mode)
)

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
)


# ---------------------------------------------------------------------------
# Table creation
# ---------------------------------------------------------------------------

def init_db() -> None:
    """Create all tables that are not yet present in the database.

    Called once at application startup. Safe to call repeatedly –
    SQLAlchemy uses CREATE TABLE IF NOT EXISTS semantics.
    """
    if DATABASE_URL.startswith("sqlite") and engine.url.database and engine.url.database != ":memory:":
        Path(engine.url.database).parent.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)


# ---------------------------------------------------------------------------
# Dependency – yields a DB session per request
# ---------------------------------------------------------------------------

def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a database session.

    The session is closed automatically after each request (even on error)
    thanks to the try/finally block.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Health / readiness helpers
# ---------------------------------------------------------------------------

def db_is_alive() -> bool:
    """Return True when the database can be reached, False otherwise.

    Used by the /ready readiness probe.
    """
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False

