"""
schemas/hotel.py — Validation shapes for hotels & rooms (Steps 5–6).
"""

from datetime import datetime

from pydantic import BaseModel, Field


class RoomOut(BaseModel):
    id: int
    hotel_id: int
    name: str
    description: str
    price_per_night: float
    capacity: int
    bed_type: str
    total_rooms: int
    image: str
    amenities: list | None = None
    is_active: bool

    model_config = {"from_attributes": True}


class HotelListItem(BaseModel):
    """Card on the listing page."""
    id: int
    name: str
    slug: str
    category: str
    address: str
    city: str
    latitude: float
    longitude: float
    rating: float
    review_count: int
    image: str
    is_featured: bool
    price_from: float = 0.0

    model_config = {"from_attributes": True}


class HotelDetail(HotelListItem):
    """Full hotel page."""
    description: str
    state: str
    images: list | None = None
    amenities: list | None = None
    rooms: list[RoomOut] = []


class ReviewOut(BaseModel):
    id: int
    user_name: str
    rating: int
    comment: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ReviewIn(BaseModel):
    rating: int = Field(ge=1, le=5, description="1–5 stars")
    comment: str = Field(default="", max_length=1000)


class HotelSearchParams(BaseModel):
    """Validated query parameters for GET /api/hotels."""
    q: str | None = Field(default=None, description="Search by name or location")
    category: str | None = Field(default=None, description="budget | mid-range | heritage | resort")
    min_price: float | None = Field(default=None, ge=0)
    max_price: float | None = Field(default=None, ge=0)
    min_rating: float | None = Field(default=None, ge=0, le=5)
    sort: str = Field(default="popularity", description="popularity | price_asc | price_desc | rating")
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=12, ge=1, le=50)
