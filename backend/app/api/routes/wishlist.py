"""
api/routes/wishlist.py — Favourite hotels (Step 8).

  GET    /api/wishlist          → current user's saved hotels (with hotel card data)
  POST   /api/wishlist/{hotel_id}   → save a hotel
  DELETE /api/wishlist/{hotel_id}   → remove it
  GET    /api/wishlist/ids      → just the hotel ids (fast heart-icon check)
"""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.deps import get_current_user
from app.core.exceptions import ConflictError, NotFoundError
from app.db.session import get_db
from app.models import Hotel, User, Wishlist
from app.schemas.hotel import HotelListItem

router = APIRouter(prefix="/wishlist", tags=["wishlist"])


def _hotel_card(hotel: Hotel) -> dict:
    item = HotelListItem.model_validate(hotel)
    item.price_from = hotel.price_from
    return item


@router.get("/ids")
def wishlist_ids(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Wishlist.hotel_id).where(Wishlist.user_id == user.id)).all()
    return {"success": True, "hotel_ids": rows}


@router.get("", response_model=list[HotelListItem])
def list_wishlist(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    hotels = db.scalars(
        select(Hotel)
        .join(Wishlist, Wishlist.hotel_id == Hotel.id)
        .where(Wishlist.user_id == user.id)
        .options(selectinload(Hotel.rooms))
        .order_by(Wishlist.created_at.desc())
    ).all()
    return [_hotel_card(h) for h in hotels]


@router.post("/{hotel_id}", status_code=201)
def add_to_wishlist(hotel_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    hotel = db.get(Hotel, hotel_id)
    if hotel is None or not hotel.is_active:
        raise NotFoundError("Hotel not found.")

    exists = db.scalar(
        select(Wishlist).where(Wishlist.user_id == user.id, Wishlist.hotel_id == hotel_id)
    )
    if exists:
        raise ConflictError("Hotel is already in your wishlist.")

    db.add(Wishlist(user_id=user.id, hotel_id=hotel_id))
    db.commit()
    return {"success": True, "message": "Added to wishlist", "hotel_id": hotel_id}


@router.delete("/{hotel_id}")
def remove_from_wishlist(hotel_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.scalar(
        select(Wishlist).where(Wishlist.user_id == user.id, Wishlist.hotel_id == hotel_id)
    )
    if row is None:
        raise NotFoundError("Hotel is not in your wishlist.")
    db.delete(row)
    db.commit()
    return {"success": True, "message": "Removed from wishlist", "hotel_id": hotel_id}
