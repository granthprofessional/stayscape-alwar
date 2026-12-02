"""
schemas/admin.py — Admin payloads for managing hotels/rooms/bookings (Step 12).
"""

from datetime import date, datetime

from pydantic import BaseModel, Field, field_validator

from app.models.hotel import HOTEL_CATEGORIES


class HotelCreateIn(BaseModel):
    name: str = Field(min_length=3, max_length=160)
    description: str = Field(default="", max_length=5000)
    category: str = Field(default="budget")
    address: str = Field(default="", max_length=255)
    city: str = Field(default="Alwar", max_length=80)
    state: str = Field(default="Rajasthan", max_length=80)
    latitude: float = Field(default=27.5530, ge=-90, le=90)
    longitude: float = Field(default=76.6346, ge=-180, le=180)
    rating: float = Field(default=4.0, ge=0, le=5)
    image: str = Field(default="", max_length=500)
    images: list[str] | None = None
    amenities: list[str] | None = None
    is_featured: bool = False

    @field_validator("category")
    @classmethod
    def valid_category(cls, v: str) -> str:
        if v not in HOTEL_CATEGORIES:
            raise ValueError(f"category must be one of {HOTEL_CATEGORIES}")
        return v


class HotelUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=3, max_length=160)
    description: str | None = Field(default=None, max_length=5000)
    category: str | None = None
    address: str | None = None
    city: str | None = None
    state: str | None = None
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    rating: float | None = Field(default=None, ge=0, le=5)
    image: str | None = None
    images: list[str] | None = None
    amenities: list[str] | None = None
    is_featured: bool | None = None
    is_active: bool | None = None

    @field_validator("category")
    @classmethod
    def valid_category(cls, v: str | None) -> str | None:
        if v is not None and v not in HOTEL_CATEGORIES:
            raise ValueError(f"category must be one of {HOTEL_CATEGORIES}")
        return v


class RoomCreateIn(BaseModel):
    hotel_id: int
    name: str = Field(min_length=3, max_length=120)
    description: str = Field(default="", max_length=2000)
    price_per_night: float = Field(gt=0, le=100000)
    capacity: int = Field(default=2, ge=1, le=12)
    bed_type: str = Field(default="1 King Bed", max_length=60)
    total_rooms: int = Field(default=10, ge=1, le=500)
    image: str = Field(default="", max_length=500)
    amenities: list[str] | None = None


class RoomUpdateIn(BaseModel):
    name: str | None = None
    description: str | None = None
    price_per_night: float | None = Field(default=None, gt=0, le=100000)
    capacity: int | None = Field(default=None, ge=1, le=12)
    bed_type: str | None = None
    total_rooms: int | None = Field(default=None, ge=1, le=500)
    image: str | None = None
    amenities: list[str] | None = None
    is_active: bool | None = None


class BookingStatusIn(BaseModel):
    status: str = Field(description="pending | confirmed | cancelled | completed")

    @field_validator("status")
    @classmethod
    def valid_status(cls, v: str) -> str:
        allowed = ("pending", "confirmed", "cancelled", "completed")
        if v not in allowed:
            raise ValueError(f"status must be one of {allowed}")
        return v


class AdminBookingOut(BaseModel):
    id: int
    reference: str
    status: str
    guest_name: str
    guest_email: str
    hotel_name: str
    room_name: str
    check_in: datetime
    check_out: datetime
    nights: int
    guests: int
    total_amount: float
    payment_status: str | None
    created_at: datetime


class AdminUserOut(BaseModel):
    id: int
    full_name: str
    email: str
    phone: str | None
    role: str
    is_active: bool
    created_at: datetime
    total_bookings: int = 0


class AdminStatsOut(BaseModel):
    demo_only: bool = True
    total_users: int
    total_hotels: int
    total_rooms: int
    total_bookings: int
    confirmed_bookings: int
    cancelled_bookings: int
    pending_bookings: int
    total_revenue: float
    total_payments: int
    occupancy_pct: float
    bookings_by_day: list[dict]
    revenue_by_category: list[dict]
    recent_bookings: list[dict]
