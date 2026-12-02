"""
api/routes/admin.py — Admin dashboard API (Step 12). REQUIRES admin role.

  GET    /api/admin/stats          → KPIs, charts & recent activity (demo data)
  GET    /api/admin/hotels         → all hotels (incl. inactive)
  POST   /api/admin/hotels         → add hotel
  PATCH  /api/admin/hotels/{id}     → edit hotel
  DELETE /api/admin/hotels/{id}     → delete hotel
  POST   /api/admin/rooms          → add room type
  PATCH  /api/admin/rooms/{id}     → edit room/price/inventory
  DELETE /api/admin/rooms/{id}     → delete room type
  GET    /api/admin/bookings       → all bookings
  PATCH  /api/admin/bookings/{id}  → change booking status
  GET    /api/admin/users          → all users (+ booking counts)
  GET    /api/admin/payments       → all demo payments
"""

import re
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.deps import get_admin_user
from app.core.exceptions import ConflictError, NotFoundError
from app.db.session import get_db
from app.models import Booking, Hotel, Payment, Review, Room, User
from app.schemas.admin import (
    AdminBookingOut,
    AdminStatsOut,
    AdminUserOut,
    BookingStatusIn,
    HotelCreateIn,
    HotelUpdateIn,
    RoomCreateIn,
    RoomUpdateIn,
)
from app.schemas.hotel import HotelListItem, RoomOut

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(get_admin_user)])


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or f"hotel-{datetime.utcnow().timestamp():.0f}"


# ---------------------------------------------------------------------------
# Analytics
# ---------------------------------------------------------------------------
@router.get("/stats", response_model=AdminStatsOut)
def stats(db: Session = Depends(get_db)):
    total_users = db.scalar(select(func.count(User.id))) or 0
    total_hotels = db.scalar(select(func.count(Hotel.id))) or 0
    total_rooms = db.scalar(select(func.count(Room.id))) or 0
    total_bookings = db.scalar(select(func.count(Booking.id))) or 0
    confirmed = db.scalar(select(func.count(Booking.id)).where(Booking.status == "confirmed")) or 0
    cancelled = db.scalar(select(func.count(Booking.id)).where(Booking.status == "cancelled")) or 0
    pending = db.scalar(select(func.count(Booking.id)).where(Booking.status == "pending")) or 0

    total_revenue = db.scalar(
        select(func.coalesce(func.sum(Payment.amount), 0)).where(Payment.status == "simulated_success")
    ) or 0
    refunded = db.scalar(
        select(func.coalesce(func.sum(Payment.amount), 0)).where(Payment.status == "refunded")
    ) or 0
    total_payments = db.scalar(select(func.count(Payment.id))) or 0

    # --- bookings per day (last 7 days) ---------------------------------
    today = datetime.utcnow().date()
    bookings_by_day = []
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        start = datetime.combine(day, datetime.min.time())
        end = start + timedelta(days=1)
        count = db.scalar(
            select(func.count(Booking.id)).where(Booking.created_at >= start, Booking.created_at < end)
        ) or 0
        bookings_by_day.append({"date": day.isoformat(), "bookings": count})

    # --- revenue split by hotel category --------------------------------
    revenue_by_category = [
        {"category": row[0] or "unknown", "revenue": float(row[1] or 0)}
        for row in db.execute(
            select(Hotel.category, func.sum(Payment.amount))
            .join(Booking, Booking.hotel_id == Hotel.id)
            .join(Payment, Payment.booking_id == Booking.id)
            .where(Payment.status.in_(("simulated_success", "refunded")))
            .group_by(Hotel.category)
        ).all()
    ]

    # --- recent bookings --------------------------------------------------
    recent = db.scalars(
        select(Booking)
        .options(selectinload(Booking.user), selectinload(Booking.hotel), selectinload(Booking.payment))
        .order_by(Booking.created_at.desc())
        .limit(8)
    ).all()
    recent_bookings = [
        {
            "reference": b.reference,
            "guest": b.user.full_name if b.user else "—",
            "hotel": b.hotel.name if b.hotel else "—",
            "status": b.status,
            "amount": b.total_amount,
            "payment_status": b.payment.status if b.payment else None,
            "created_at": b.created_at.isoformat(),
        }
        for b in recent
    ]

    # --- rough occupancy: confirmed nights / (rooms × 30 days) -----------
    confirmed_nights = db.scalar(
        select(func.coalesce(func.sum(Booking.nights), 0)).where(Booking.status == "confirmed")
    ) or 0
    room_units = db.scalar(select(func.coalesce(func.sum(Room.total_rooms), 0))) or 1
    occupancy_pct = round(min(confirmed_nights / max(room_units * 30, 1) * 100, 100), 1)

    return AdminStatsOut(
        total_users=total_users,
        total_hotels=total_hotels,
        total_rooms=total_rooms,
        total_bookings=total_bookings,
        confirmed_bookings=confirmed,
        cancelled_bookings=cancelled,
        pending_bookings=pending,
        total_revenue=round(float(total_revenue) - float(refunded), 2),
        total_payments=total_payments,
        occupancy_pct=occupancy_pct,
        bookings_by_day=bookings_by_day,
        revenue_by_category=revenue_by_category,
        recent_bookings=recent_bookings,
    )


# ---------------------------------------------------------------------------
# Hotels CRUD
# ---------------------------------------------------------------------------
@router.get("/hotels", response_model=list[HotelListItem])
def all_hotels(db: Session = Depends(get_db)):
    hotels = db.scalars(
        select(Hotel).options(selectinload(Hotel.rooms)).order_by(Hotel.id)
    ).all()
    out = []
    for h in hotels:
        item = HotelListItem.model_validate(h)
        item.price_from = h.price_from
        out.append(item)
    return out


@router.post("/hotels", status_code=201)
def create_hotel(payload: HotelCreateIn, db: Session = Depends(get_db)):
    slug = _slugify(payload.name)
    if db.scalar(select(Hotel).where(Hotel.slug == slug)):
        raise ConflictError("A hotel with this name already exists.")
    hotel = Hotel(**payload.model_dump(), slug=slug)
    db.add(hotel)
    db.commit()
    db.refresh(hotel)
    return {"success": True, "message": "Hotel created", "hotel_id": hotel.id}


@router.patch("/hotels/{hotel_id}")
def update_hotel(hotel_id: int, payload: HotelUpdateIn, db: Session = Depends(get_db)):
    hotel = db.get(Hotel, hotel_id)
    if hotel is None:
        raise NotFoundError("Hotel not found.")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(hotel, field, value)
    db.commit()
    return {"success": True, "message": "Hotel updated", "hotel_id": hotel.id}


@router.delete("/hotels/{hotel_id}")
def delete_hotel(hotel_id: int, db: Session = Depends(get_db)):
    hotel = db.get(Hotel, hotel_id)
    if hotel is None:
        raise NotFoundError("Hotel not found.")
    db.delete(hotel)   # cascades to rooms/reviews
    db.commit()
    return {"success": True, "message": "Hotel deleted (demo data)"}


# ---------------------------------------------------------------------------
# Rooms CRUD
# ---------------------------------------------------------------------------
@router.post("/rooms", status_code=201)
def create_room(payload: RoomCreateIn, db: Session = Depends(get_db)):
    if db.get(Hotel, payload.hotel_id) is None:
        raise NotFoundError("Hotel not found.")
    room = Room(**payload.model_dump())
    db.add(room)
    db.commit()
    db.refresh(room)
    return {"success": True, "message": "Room type added", "room_id": room.id}


@router.patch("/rooms/{room_id}")
def update_room(room_id: int, payload: RoomUpdateIn, db: Session = Depends(get_db)):
    room = db.get(Room, room_id)
    if room is None:
        raise NotFoundError("Room type not found.")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(room, field, value)
    db.commit()
    return {"success": True, "message": "Room updated", "room_id": room.id}


@router.delete("/rooms/{room_id}")
def delete_room(room_id: int, db: Session = Depends(get_db)):
    room = db.get(Room, room_id)
    if room is None:
        raise NotFoundError("Room type not found.")
    db.delete(room)
    db.commit()
    return {"success": True, "message": "Room type deleted"}


@router.get("/rooms/{hotel_id}", response_model=list[RoomOut])
def rooms_of_hotel(hotel_id: int, db: Session = Depends(get_db)):
    rooms = db.scalars(select(Room).where(Room.hotel_id == hotel_id).order_by(Room.price_per_night)).all()
    return rooms


# ---------------------------------------------------------------------------
# Bookings / users / payments
# ---------------------------------------------------------------------------
def _admin_booking_out(b: Booking) -> AdminBookingOut:
    return AdminBookingOut(
        id=b.id, reference=b.reference, status=b.status,
        guest_name=b.user.full_name if b.user else "—",
        guest_email=b.user.email if b.user else "—",
        hotel_name=b.hotel.name if b.hotel else "—",
        room_name=b.room.name if b.room else "—",
        check_in=b.check_in, check_out=b.check_out, nights=b.nights, guests=b.guests,
        total_amount=b.total_amount,
        payment_status=b.payment.status if b.payment else None,
        created_at=b.created_at,
    )


@router.get("/bookings", response_model=list[AdminBookingOut])
def all_bookings(db: Session = Depends(get_db)):
    bookings = db.scalars(
        select(Booking)
        .options(selectinload(Booking.user), selectinload(Booking.hotel), selectinload(Booking.room),
                 selectinload(Booking.payment))
        .order_by(Booking.created_at.desc())
    ).all()
    return [_admin_booking_out(b) for b in bookings]


@router.patch("/bookings/{booking_id}")
def update_booking_status(booking_id: int, payload: BookingStatusIn, db: Session = Depends(get_db)):
    booking = db.scalar(
        select(Booking).where(Booking.id == booking_id).options(selectinload(Booking.payment))
    )
    if booking is None:
        raise NotFoundError("Booking not found.")
    booking.status = payload.status
    db.commit()
    return {"success": True, "message": f"Booking set to '{payload.status}' (demo)"}


@router.get("/users", response_model=list[AdminUserOut])
def all_users(db: Session = Depends(get_db)):
    users = db.scalars(select(User).order_by(User.created_at.desc())).all()
    counts = dict(
        db.execute(
            select(Booking.user_id, func.count(Booking.id)).group_by(Booking.user_id)
        ).all()
    )
    return [
        AdminUserOut(
            id=u.id, full_name=u.full_name, email=u.email, phone=u.phone,
            role=u.role, is_active=u.is_active, created_at=u.created_at,
            total_bookings=counts.get(u.id, 0),
        )
        for u in users
    ]


@router.patch("/users/{user_id}")
def toggle_user(user_id: int, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if user is None:
        raise NotFoundError("User not found.")
    if user.role == "admin":
        raise ConflictError("Admin accounts cannot be deactivated (demo safety).")
    user.is_active = not user.is_active
    db.commit()
    return {"success": True, "message": f"User {'activated' if user.is_active else 'deactivated'}"}


@router.get("/payments")
def all_payments(db: Session = Depends(get_db)):
    rows = db.execute(
        select(Payment, Booking, User)
        .join(Booking, Booking.id == Payment.booking_id)
        .join(User, User.id == Booking.user_id)
        .order_by(Payment.created_at.desc())
    ).all()
    return {
        "demo_only": True,
        "note": "All rows below are simulated payments — no real money moved.",
        "payments": [
            {
                "id": p.id,
                "transaction_id": p.transaction_id,
                "amount": p.amount,
                "method": p.method,
                "status": p.status,
                "demo_only": p.demo_only,
                "booking_reference": b.reference,
                "guest": u.full_name,
                "created_at": p.created_at.isoformat(),
            }
            for p, b, u in rows
        ],
    }
