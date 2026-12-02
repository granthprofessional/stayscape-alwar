"""
models/hotel.py — hotels, rooms and reviews (Step 3).

  hotels → sample properties in Alwar, Rajasthan (demo data only)
  rooms  → room types per hotel with price & inventory
  reviews→ user ratings/comments (demo)
"""

from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

# Allowed hotel categories (validated in schemas too)
HOTEL_CATEGORIES = ("budget", "mid-range", "heritage", "resort")


class Hotel(Base):
    __tablename__ = "hotels"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(180), unique=True, index=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    category: Mapped[str] = mapped_column(String(20), nullable=False, default="budget")  # see HOTEL_CATEGORIES
    address: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    city: Mapped[str] = mapped_column(String(80), nullable=False, default="Alwar")
    state: Mapped[str] = mapped_column(String(80), nullable=False, default="Rajasthan")
    latitude: Mapped[float] = mapped_column(Float, nullable=False, default=27.5530)   # Alwar default
    longitude: Mapped[float] = mapped_column(Float, nullable=False, default=76.6346)
    rating: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)          # avg 0–5
    review_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    image: Mapped[str] = mapped_column(String(500), nullable=False, default="")        # main card image
    images: Mapped[list | None] = mapped_column(JSON, nullable=True)                   # gallery
    amenities: Mapped[list | None] = mapped_column(JSON, nullable=True)                 # ["WiFi","Pool",...]
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    # relations
    rooms = relationship("Room", back_populates="hotel", cascade="all, delete-orphan")
    reviews = relationship("Review", back_populates="hotel", cascade="all, delete-orphan")

    @property
    def price_from(self) -> float:
        """Lowest room price — used on hotel cards."""
        return min((room.price_per_night for room in self.rooms), default=0.0)

    def __repr__(self) -> str:
        return f"<Hotel {self.name} ({self.category})>"


class Room(Base):
    __tablename__ = "rooms"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    hotel_id: Mapped[int] = mapped_column(ForeignKey("hotels.id", ondelete="CASCADE"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)               # "Deluxe King Room"
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    price_per_night: Mapped[float] = mapped_column(Float, nullable=False)        # INR (demo)
    capacity: Mapped[int] = mapped_column(Integer, default=2, nullable=False)    # max guests
    bed_type: Mapped[str] = mapped_column(String(60), default="1 King Bed", nullable=False)
    total_rooms: Mapped[int] = mapped_column(Integer, default=10, nullable=False)     # inventory
    image: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    amenities: Mapped[list | None] = mapped_column(JSON, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    hotel = relationship("Hotel", back_populates="rooms")

    def __repr__(self) -> str:
        return f"<Room {self.name} @{self.hotel_id} ₹{self.price_per_night}>"


class Review(Base):
    __tablename__ = "reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    hotel_id: Mapped[int] = mapped_column(ForeignKey("hotels.id", ondelete="CASCADE"), index=True, nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    rating: Mapped[int] = mapped_column(Integer, nullable=False)                 # 1–5
    comment: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    hotel = relationship("Hotel", back_populates="reviews")
    user = relationship("User", back_populates="reviews")
