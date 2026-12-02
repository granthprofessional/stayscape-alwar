"""
api/routes/bookings.py — Availability, quotes, booking & cancellation (Step 9).

  GET  /api/rooms/{room_id}/availability  → free rooms + price quote for dates
  POST /api/quotes                        → price breakdown (any room, optional coupon)
  POST /api/coupons/validate              → check a demo coupon code
  POST /api/bookings                      → create booking (status: pending)
  GET  /api/bookings                      → my booking history
  GET  /api/bookings/{id}                 → one of my bookings
  POST /api/bookings/{id}/cancel          → cancel (auto demo refund if paid)
"""

import random
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.deps import get_current_user
from app.core.exceptions import BadRequestError, ForbiddenError, NotFoundError
from app.db.session import get_db
from app.models import Booking, Coupon, Hotel, Payment, Room, User
from app.schemas.booking import (
    AvailabilityOut,
    BookingCreateIn,
    BookingOut,
    CouponIn,
    CouponOut,
    QuoteIn,
    QuoteOut,
)
from app.services import availability as availability_service

router = APIRouter(tags=["bookings"])


def _booking_out(b: Booking) -> BookingOut:
    return BookingOut(
        id=b.id,
        reference=b.reference,
        status=b.status,
        hotel_id=b.hotel_id,
        hotel_name=b.hotel.name if b.hotel else "",
        hotel_image=b.hotel.image if b.hotel else "",
        room_id=b.room_id,
        room_name=b.room.name if b.room else "",
        check_in=b.check_in,
        check_out=b.check_out,
        nights=b.nights,
        guests=b.guests,
        rooms_count=b.rooms_count,
        total_amount=b.total_amount,
        discount_amount=b.discount_amount,
        coupon_code=b.coupon_code,
        special_requests=b.special_requests,
        payment_status=b.payment.status if b.payment else None,
        demo_only=True,
        created_at=b.created_at,
    )


def _next_reference(db: Session) -> str:
    """SA-<year>-<zero padded sequence> (demo reference format)."""
    year = datetime.utcnow().year
    count = db.scalar(select(func.count(Booking.id))) or 0
    return f"SA-{year}-{count + 1:04d}"


# ---------------------------------------------------------------------------
# Availability for one room type
# ---------------------------------------------------------------------------
@router.get("/rooms/{room_id}/availability", response_model=AvailabilityOut)
def room_availability(
    room_id: int,
    check_in: datetime = Query(...),
    check_out: datetime = Query(...),
    rooms_count: int = Query(default=1, ge=1, le=5),
    db: Session = Depends(get_db),
):
    room = db.get(Room, room_id)
    if room is None:
        raise NotFoundError("Room type not found.")

    nights = availability_service.validate_stay_dates(check_in, check_out)
    booked = availability_service.booked_room_count(db, room_id, check_in, check_out)
    free = max(room.total_rooms - booked, 0)
    quote = availability_service.quote_price(db, room_id, nights, rooms_count)

    return AvailabilityOut(
        room_id=room_id,
        check_in=check_in.date(),
        check_out=check_out.date(),
        nights=nights,
        total_rooms=room.total_rooms,
        booked=booked,
        available=free,
        quote=quote,
    )


# ---------------------------------------------------------------------------
# Price quote (used by the booking page before committing)
# ---------------------------------------------------------------------------
@router.post("/quotes", response_model=QuoteOut)
def price_quote(payload: QuoteIn, db: Session = Depends(get_db)):
    nights = availability_service.validate_stay_dates(
        datetime.combine(payload.check_in, datetime.min.time()),
        datetime.combine(payload.check_out, datetime.min.time()),
    )
    quote = availability_service.quote_price(
        db, payload.room_id, nights, payload.rooms_count, payload.coupon_code
    )
    return QuoteOut(quote=quote)


@router.post("/coupons/validate", response_model=CouponOut)
def validate_coupon(payload: CouponIn, db: Session = Depends(get_db)):
    """Validate a demo coupon against a subtotal."""
    code = payload.code.upper().strip()
    coupon = db.scalar(select(Coupon).where(Coupon.code == code, Coupon.is_active.is_(True)))
    if coupon is None:
        return CouponOut(valid=False, code=code, message=f"Coupon '{code}' is not valid (demo codes only).")
    if payload.subtotal and payload.subtotal < coupon.min_amount:
        return CouponOut(
            valid=False, code=code,
            message=f"Requires minimum booking of ₹{coupon.min_amount:,.0f}.",
        )

    discount = 0.0
    if payload.subtotal:
        discount = min(payload.subtotal * coupon.discount_percent / 100.0, coupon.max_discount)
    return CouponOut(
        valid=True, code=code, discount_percent=coupon.discount_percent,
        discount_amount=round(discount, 2),
        message=f"Coupon applied — {coupon.discount_percent:.0f}% off (demo).",
    )


# ---------------------------------------------------------------------------
# Create booking
# ---------------------------------------------------------------------------
@router.post("/bookings", response_model=BookingOut, status_code=201)
def create_booking(payload: BookingCreateIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    room = db.get(Room, payload.room_id)
    if room is None or not room.is_active:
        raise NotFoundError("Selected room type is not available.")

    check_in = datetime.combine(payload.check_in, datetime.min.time())
    check_out = datetime.combine(payload.check_out, datetime.min.time())

    nights = availability_service.validate_stay_dates(check_in, check_out)
    if payload.guests > room.capacity * payload.rooms_count:
        raise BadRequestError(
            f"{payload.guests} guests exceed capacity ({room.capacity} per room × {payload.rooms_count})."
        )

    # real-time availability check (locks nothing in this demo, but validates)
    availability_service.ensure_available(db, room.id, check_in, check_out, payload.rooms_count)

    quote = availability_service.quote_price(
        db, room.id, nights, payload.rooms_count, payload.coupon_code
    )

    booking = Booking(
        reference=_next_reference(db),
        user_id=user.id,
        hotel_id=room.hotel_id,
        room_id=room.id,
        check_in=check_in,
        check_out=check_out,
        nights=nights,
        guests=payload.guests,
        rooms_count=payload.rooms_count,
        total_amount=quote["total"],
        coupon_code=(payload.coupon_code or "").upper() or None,
        discount_amount=quote["discount"],
        status="pending",          # → confirmed after simulated payment
        special_requests=payload.special_requests,
    )
    db.add(booking)
    db.commit()
    db.refresh(booking)
    return _booking_out(booking)


# ---------------------------------------------------------------------------
# History / detail / cancel
# ---------------------------------------------------------------------------
def _my_booking(booking_id: int, user: User, db: Session) -> Booking:
    booking = db.scalar(
        select(Booking)
        .where(Booking.id == booking_id)
        .options(selectinload(Booking.payment), selectinload(Booking.hotel), selectinload(Booking.room))
    )
    if booking is None:
        raise NotFoundError("Booking not found.")
    if booking.user_id != user.id and user.role != "admin":
        raise ForbiddenError("You can only view your own bookings.")
    return booking


@router.get("/bookings", response_model=list[BookingOut])
def my_bookings(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    bookings = db.scalars(
        select(Booking)
        .where(Booking.user_id == user.id)
        .options(selectinload(Booking.payment), selectinload(Booking.hotel), selectinload(Booking.room))
        .order_by(Booking.created_at.desc())
    ).all()
    return [_booking_out(b) for b in bookings]


@router.get("/bookings/{booking_id}", response_model=BookingOut)
def get_booking(booking_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _booking_out(_my_booking(booking_id, user, db))


@router.post("/bookings/{booking_id}/cancel", response_model=BookingOut)
def cancel_booking(booking_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    Cancel a pending/confirmed booking. If a demo payment was captured,
    it is automatically marked 'refunded' (simulated).
    """
    booking = _my_booking(booking_id, user, db)

    if booking.status == "cancelled":
        raise BadRequestError("This booking is already cancelled.")
    if booking.status == "completed":
        raise BadRequestError("Completed bookings cannot be cancelled.")

    booking.status = "cancelled"
    if booking.payment is not None and booking.payment.status == "simulated_success":
        booking.payment.status = "refunded"   # demo refund
    db.commit()
    db.refresh(booking)
    return _booking_out(booking)
