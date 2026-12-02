"""
schemas/booking.py — Validation for bookings, availability, coupons & demo
payments (Steps 9–10).
"""

from datetime import date, datetime

from pydantic import BaseModel, Field, model_validator


class BookingCreateIn(BaseModel):
    room_id: int
    check_in: date = Field(description="YYYY-MM-DD")
    check_out: date = Field(description="YYYY-MM-DD")
    guests: int = Field(default=1, ge=1, le=12)
    rooms_count: int = Field(default=1, ge=1, le=5)
    coupon_code: str | None = Field(default=None, max_length=30)
    special_requests: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def dates_ordered(self) -> "BookingCreateIn":
        if self.check_out <= self.check_in:
            raise ValueError("check_out must be after check_in")
        return self


class QuoteIn(BaseModel):
    room_id: int
    check_in: date
    check_out: date
    rooms_count: int = Field(default=1, ge=1, le=5)
    coupon_code: str | None = Field(default=None, max_length=30)

    @model_validator(mode="after")
    def dates_ordered(self) -> "QuoteIn":
        if self.check_out <= self.check_in:
            raise ValueError("check_out must be after check_in")
        return self


class AvailabilityOut(BaseModel):
    room_id: int
    check_in: date
    check_out: date
    nights: int
    total_rooms: int
    booked: int
    available: int
    quote: dict   # price breakdown from services.availability.quote_price


class QuoteOut(BaseModel):
    quote: dict


class BookingOut(BaseModel):
    id: int
    reference: str
    status: str
    hotel_id: int
    hotel_name: str
    hotel_image: str
    room_id: int
    room_name: str
    check_in: datetime
    check_out: datetime
    nights: int
    guests: int
    rooms_count: int
    total_amount: float
    discount_amount: float
    coupon_code: str | None
    special_requests: str | None
    payment_status: str | None = None
    demo_only: bool = True
    created_at: datetime


class CouponIn(BaseModel):
    code: str = Field(min_length=3, max_length=30)
    subtotal: float = Field(default=0, ge=0)


class CouponOut(BaseModel):
    valid: bool
    code: str
    discount_percent: float = 0
    discount_amount: float = 0
    message: str


class CheckoutIn(BaseModel):
    booking_id: int
    method: str = Field(default="upi", description="upi | card | netbanking")
    simulate_success: bool = Field(
        default=True,
        description="DEMO control: choose the simulated outcome (true = success, false = failure)",
    )


class PaymentOut(BaseModel):
    id: int
    booking_id: int
    transaction_id: str
    amount: float
    currency: str
    method: str
    status: str
    demo_only: bool
    created_at: datetime
