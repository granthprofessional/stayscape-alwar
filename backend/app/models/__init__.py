"""
models/__init__.py — Imports every table model so that:

    Base.metadata.create_all(engine)      # creates ALL tables
    from app.models import User, Hotel...  # clean imports elsewhere

Add a new import line whenever you create a new model file.
"""

from app.models.booking import Booking, Payment
from app.models.coupon import Coupon
from app.models.hotel import HOTEL_CATEGORIES, Hotel, Review, Room
from app.models.user import PasswordResetToken, User
from app.models.wishlist import Wishlist

__all__ = [
    "User",
    "PasswordResetToken",
    "Hotel",
    "Room",
    "Review",
    "Booking",
    "Payment",
    "Wishlist",
    "Coupon",
    "HOTEL_CATEGORIES",
]
