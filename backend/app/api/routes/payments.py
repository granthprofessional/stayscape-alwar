"""
api/routes/payments.py — SIMULATED checkout & receipts (Step 10).

COLLEGE DEMO — there is NO Razorpay SDK and NO real gateway here.

  POST /api/payments/checkout      → simulate success/failure (student picks),
                                     marks booking confirmed on success
  GET  /api/payments/{booking_id}/receipt → demo receipt for a booking
  POST /api/payments/{payment_id}/refund  → demo refund (admin only)
"""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.deps import get_admin_user, get_current_user
from app.core.exceptions import ForbiddenError, NotFoundError
from app.db.session import get_db
from app.models import Booking, Payment, User
from app.schemas.booking import CheckoutIn, PaymentOut
from app.services import payment_sim

router = APIRouter(prefix="/payments", tags=["payments (demo)"])


def _payment_out(p: Payment) -> PaymentOut:
    return PaymentOut(
        id=p.id,
        booking_id=p.booking_id,
        transaction_id=p.transaction_id,
        amount=p.amount,
        currency=p.currency,
        method=p.method,
        status=p.status,
        demo_only=True,
        created_at=p.created_at,
    )


@router.post("/checkout", response_model=PaymentOut)
def checkout(payload: CheckoutIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    DEMO CHECKOUT — simulates the gateway step.

    Body example (Swagger or frontend):
      {"booking_id": 1, "method": "upi", "simulate_success": true}
    """
    booking = db.scalar(
        select(Booking)
        .where(Booking.id == payload.booking_id)
        .options(selectinload(Booking.payment))
    )
    if booking is None:
        raise NotFoundError("Booking not found.")
    if booking.user_id != user.id:
        raise ForbiddenError("You can only pay for your own bookings.")

    payment = payment_sim.create_payment_record(
        db=db,
        booking=booking,
        method=payload.method,
        simulate_success=payload.simulate_success,
    )
    return _payment_out(payment)


@router.get("/{booking_id}/receipt")
def receipt(booking_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Demo receipt (clearly labelled 'DEMO ONLY')."""
    booking = db.scalar(
        select(Booking)
        .where(Booking.id == booking_id)
        .options(selectinload(Booking.payment), selectinload(Booking.hotel))
    )
    if booking is None:
        raise NotFoundError("Booking not found.")
    if booking.user_id != user.id and user.role != "admin":
        raise ForbiddenError("You can only view your own receipts.")
    if booking.payment is None:
        raise NotFoundError("No payment recorded for this booking yet.")

    payload = payment_sim.receipt_payload(booking.payment)
    payload["booking_status"] = booking.status
    return payload


@router.post("/{payment_id}/refund", response_model=PaymentOut)
def refund(payment_id: int, admin: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    """Admin-triggered DEMO refund (no real money moves)."""
    payment = db.get(Payment, payment_id)
    if payment is None:
        raise NotFoundError("Payment not found.")
    payment = payment_sim.refund_payment(db, payment)
    return _payment_out(payment)
