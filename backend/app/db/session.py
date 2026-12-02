"""
db/session.py — Database engine & session management (Step 3).

  * engine    → one pooled connection pool to PostgreSQL (from .env DATABASE_URL)
  * get_db()  → FastAPI dependency that yields a session per request and
                always closes it afterwards.

Usage in routes:

    from fastapi import Depends
    from sqlalchemy.orm import Session
    from app.db.session import get_db

    @router.get("/hotels")
    def list_hotels(db: Session = Depends(get_db)):
        ...
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

# `future=True` → SQLAlchemy 2.0 style API
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,   # verify connections before use (avoids stale-connection errors)
    future=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False,
    class_=Session,
)


def get_db():
    """FastAPI dependency: one DB session per request, always closed."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
