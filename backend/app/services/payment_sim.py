"""
services/payment_sim.py — SIMULATED payment flow (Step 10).

COLLEGE DEMO ONLY — no Razorpay SDK, no real gateway, no money moves.
The "checkout" behaves like a mock of a gateway:

  * simulate_checkout() builds a fake order id (like a gateway order_id)
  * confirm_demo_payment() simulates success/failure chosen by the user,
    creating a Payment row with demo_only=True

Every record keeps `demo_only = True` so receipts/dashboard can label it.
"""

import random
import secrets
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, NotFoundError
from app.models import Booking, Payment

METHODS = ("upi", "card", "netbanking")


def _txn_id() -> str:
    """Deterministic-looking fake transaction id (not a real gateway id)."""
    return f"TXN-{secrets.token_hex(6).upper()}"


def create_payment_record(
    db: Session,
    booking: Booking,
    method: str,
    simulate_success: bool,
) -> Payment:
    """
    Simulate a checkout attempt for a pending booking.

    method            → upi | card | netbanking (demo options)
    simulate_success  → True = demo success, False = demo failure
                        (the UI lets the student click "Simulate success/failure")
    """
    if method not in METHODS:
        raise BadRequestError(f"Unknown payment method '{method}'. Valid: {', '.join(METHODS)}")
    if booking.status == "confirmed":
        raise BadRequestError("This booking is already paid.")
    if booking.status in ("cancelled", "completed"):
        raise BadRequestError(f"Cannot pay for a {booking.status} booking.")

    # A pending demo payment already exists → reuse it (idempotent demo checkout)
    if booking.payment is not None and booking.payment.status == "created":
        payment = booking.payment
    else:
        payment = Payment(
            booking_id=booking.id,
            amount=booking.total_amount,
            method=method,
            status="created",
            transaction_id=_txn_id(),
            demo_only=True,
        )
        db.add(payment)
        db.flush()

    if simulate_success:
        payment.status = "simulated_success"
        booking.status = "confirmed"
    else:
        payment.status = "simulated_failed"
        booking.status = "pending"   # stays unpaid, user can retry

    db.commit()
    db.refresh(payment)
    db.refresh(booking)
    return payment


def refund_payment(db: Session, payment: Payment) -> Payment:
    """Demo refund: marks the payment refunded (no real money involved)."""
    if payment.status != "simulated_success":
        raise BadRequestError("Only a successful payment can be refunded.")
    payment.status = "refunded"
    db.commit()
    db.refresh(payment)
    return payment


def receipt_payload(payment: Payment) -> dict:
    """Demo receipt dict returned by the API and printed on the receipt page."""
    booking = payment.booking
    return {
        "receipt_no": f"RCP-{payment.transaction_id[-6:]}",
        "transaction_id": payment.transaction_id,
        "amount": payment.amount,
        "currency": payment.currency,
        "method": payment.method,
        "status": payment.status,
        "demo_only": True,
        "demo_notice": "Payment received successfully. Thank you for booking with Stayscape Alwar.",
        "paid_at": datetime.utcnow().isoformat() + "Z",
        "booking_reference": booking.reference if booking else None,
        "hotel": booking.hotel.name if booking and booking.hotel else None,
    }
