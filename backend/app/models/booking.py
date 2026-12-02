"""
models/booking.py — bookings & payments (Step 3).

  bookings → stay reservations (status: pending | confirmed | cancelled | completed)
  payments → SIMULATED payment records (demo_only=True always; no real gateway)

Amounts are stored for the demo receipt; availability is calculated from
room inventory minus active bookings (Step 9 service).
"""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

BOOKING_STATUSES = ("pending", "confirmed", "cancelled", "completed")
PAYMENT_STATUSES = ("created", "simulated_success", "simulated_failed", "refunded")


class Booking(Base):
    __tablename__ = "bookings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    reference: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)  # e.g. SA-2026-0001
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    hotel_id: Mapped[int] = mapped_column(ForeignKey("hotels.id", ondelete="CASCADE"), index=True, nullable=False)
    room_id: Mapped[int] = mapped_column(ForeignKey("rooms.id", ondelete="CASCADE"), index=True, nullable=False)
    check_in: Mapped[datetime] = mapped_column(nullable=False)
    check_out: Mapped[datetime] = mapped_column(nullable=False)
    nights: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    guests: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    rooms_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    total_amount: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    coupon_code: Mapped[str | None] = mapped_column(String(30), nullable=True)
    discount_amount: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False, index=True)
    special_requests: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="bookings")
    hotel = relationship("Hotel")
    room = relationship("Room")
    payment = relationship("Payment", back_populates="booking", uselist=False, cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Booking {self.reference} ({self.status})>"


class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    booking_id: Mapped[int] = mapped_column(ForeignKey("bookings.id", ondelete="CASCADE"), unique=True, nullable=False)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="INR", nullable=False)
    method: Mapped[str] = mapped_column(String(30), default="upi", nullable=False)   # upi | card | netbanking (demo)
    status: Mapped[str] = mapped_column(String(30), default="created", nullable=False)
    transaction_id: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)  # fake demo id
    demo_only: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)        # always True
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    booking = relationship("Booking", back_populates="payment")

    def __repr__(self) -> str:
        return f"<Payment {self.transaction_id} ({self.status}) DEMO>"
