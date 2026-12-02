"""
db/base.py — SQLAlchemy declarative base (Step 3).

Every table model inherits from `Base`, which lets us create all tables at
once with:

    Base.metadata.create_all(bind=engine)
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all ORM models."""
    pass
