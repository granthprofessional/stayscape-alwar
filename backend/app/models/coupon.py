"""
models/coupon.py — demo discount coupons (Steps 9–10).

Fictional codes with fixed discount %; validated server-side at booking time.
"""

from sqlalchemy import Boolean, DateTime, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Coupon(Base):
    __tablename__ = "coupons"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(30), unique=True, index=True, nullable=False)
    discount_percent: Mapped[float] = mapped_column(Float, nullable=False)     # e.g. 10 = 10%
    max_discount: Mapped[float] = mapped_column(Float, default=1000, nullable=False)  # cap in ₹
    min_amount: Mapped[float] = mapped_column(Float, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    description: Mapped[str] = mapped_column(String(200), default="Demo coupon", nullable=False)

    def __repr__(self) -> str:
        return f"<Coupon {self.code} -{self.discount_percent}%>"
