"""
services/availability.py — Room availability & pricing rules (Step 9).

Availability = total_rooms − overlapping bookings (pending/confirmed) for the
requested [check_in, check_out) window. Nights are counted with the usual
hotel convention: check-in day counted, check-out day not counted.
"""

from datetime import datetime

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.models import Booking, Room

BUSY_STATUSES = ("pending", "confirmed")


def calculate_nights(check_in: datetime, check_out: datetime) -> int:
    """Whole nights between two dates (check-out day not charged)."""
    delta = check_out.date() - check_in.date()
    return delta.days


def validate_stay_dates(check_in: datetime, check_out: datetime) -> int:
    """Validate date range and return nights."""
    if check_in.tzinfo is not None:
        check_in = check_in.replace(tzinfo=None)
    if check_out.tzinfo is not None:
        check_out = check_out.replace(tzinfo=None)

    today = datetime.utcnow().date()
    if check_in.date() < today:
        raise BadRequestError("Check-in date cannot be in the past.")
    if check_out.date() <= check_in.date():
        raise BadRequestError("Check-out must be at least one day after check-in.")
    nights = calculate_nights(check_in, check_out)
    if nights > 30:
        raise BadRequestError("Demo bookings are limited to 30 nights.")
    return nights


def booked_room_count(db: Session, room_id: int, check_in: datetime, check_out: datetime) -> int:
    """Rooms of this type already taken for the date range."""
    stmt = select(func.coalesce(func.sum(Booking.rooms_count), 0)).where(
        Booking.room_id == room_id,
        Booking.status.in_(BUSY_STATUSES),
        Booking.check_in < check_out,   # overlap: existing check-in < new check-out
        Booking.check_out > check_in,   # and existing check-out > new check-in
    )
    return int(db.scalar(stmt) or 0)


def available_rooms(db: Session, room_id: int, check_in: datetime, check_out: datetime) -> int:
    """Free rooms of this type for the range (never negative)."""
    room = db.get(Room, room_id)
    if room is None:
        raise NotFoundError("Room type not found.")
    booked = booked_room_count(db, room_id, check_in, check_out)
    return max(room.total_rooms - booked, 0)


def ensure_available(db: Session, room_id: int, check_in: datetime, check_out: datetime, rooms_needed: int = 1) -> None:
    """Raise ConflictError if not enough free rooms."""
    free = available_rooms(db, room_id, check_in, check_out)
    if free < rooms_needed:
        raise ConflictError(
            f"Only {free} room(s) available for the selected dates. Please choose different dates."
        )


def quote_price(db: Session, room_id: int, nights: int, rooms_count: int, coupon_code: str | None = None) -> dict:
    """
    Demo price breakdown:
        subtotal  = price_per_night × nights × rooms_count
        discount  = coupon % (capped), only if subtotal ≥ min_amount
        total     = subtotal − discount
    """
    room = db.get(Room, room_id)
    if room is None:
        raise NotFoundError("Room type not found.")

    subtotal = round(room.price_per_night * nights * rooms_count, 2)
    discount = 0.0

    if coupon_code:
        from app.models import Coupon
        from sqlalchemy import select as _select

        coupon = db.scalar(
            _select(Coupon).where(Coupon.code == coupon_code.upper(), Coupon.is_active.is_(True))
        )
        if coupon is None:
            raise BadRequestError(f"Invalid coupon code '{coupon_code}'.")
        if subtotal < coupon.min_amount:
            raise BadRequestError(f"This coupon requires a minimum booking of ₹{coupon.min_amount:,.0f}.")
        discount = min(subtotal * coupon.discount_percent / 100.0, coupon.max_discount)

    return {
        "price_per_night": room.price_per_night,
        "nights": nights,
        "rooms_count": rooms_count,
        "subtotal": round(subtotal, 2),
        "discount": round(discount, 2),
        "total": round(subtotal - discount, 2),
        "currency": "INR",
        "demo_note": "Includes all taxes · Free cancellation up to 24 hours before check-in",
    }
