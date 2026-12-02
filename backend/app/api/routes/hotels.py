"""
api/routes/hotels.py — Listing, search, filtering, sorting & detail (Steps 5–6).

Endpoints
  GET  /api/hotels        → list + search + filter + sort + pagination (public)
  GET  /api/hotels/{id}   → hotel detail incl. room types (public)
  GET  /api/hotels/{id}/reviews → reviews for a hotel (public)
  POST /api/hotels/{id}/reviews → leave a review (logged-in, Step 9/13)
  GET  /api/categories    → valid category values for the filter UI
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.deps import get_current_user
from app.core.exceptions import BadRequestError, NotFoundError
from app.db.session import get_db
from app.models import HOTEL_CATEGORIES, Hotel, Review, Room, User
from app.schemas import PaginatedResponse
from app.schemas.hotel import HotelDetail, HotelListItem, ReviewIn, ReviewOut

router = APIRouter(tags=["hotels"])

VALID_SORTS = ("popularity", "price_asc", "price_desc", "rating")


# ---------------------------------------------------------------------------
# GET /api/categories — filter chips for the UI
# ---------------------------------------------------------------------------
@router.get("/categories")
def list_categories():
    labels = {"budget": "Budget", "mid-range": "Mid-range", "heritage": "Heritage", "resort": "Resorts"}
    return {"success": True, "categories": [{"value": c, "label": labels[c]} for c in HOTEL_CATEGORIES]}


# ---------------------------------------------------------------------------
# GET /api/hotels — the main listing endpoint
# ---------------------------------------------------------------------------
@router.get("/hotels", response_model=PaginatedResponse[HotelListItem])
def list_hotels(
    q: str | None = Query(default=None, description="Search by hotel name or location"),
    category: str | None = Query(default=None),
    min_price: float | None = Query(default=None, ge=0),
    max_price: float | None = Query(default=None, ge=0),
    min_rating: float | None = Query(default=None, ge=0, le=5),
    sort: str = Query(default="popularity"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=50),
    db: Session = Depends(get_db),
):
    if category and category not in HOTEL_CATEGORIES:
        raise BadRequestError(f"Unknown category '{category}'. Valid: {', '.join(HOTEL_CATEGORIES)}")
    if sort not in VALID_SORTS:
        raise BadRequestError(f"Unknown sort '{sort}'. Valid: {', '.join(VALID_SORTS)}")

    # --- base query: only active hotels with their rooms -------------------
    stmt = (
        select(Hotel)
        .where(Hotel.is_active.is_(True))
        .options(selectinload(Hotel.rooms))
    )

    # --- search: name, address, city (case-insensitive partial match) ------
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                Hotel.name.ilike(like),
                Hotel.address.ilike(like),
                Hotel.city.ilike(like),
            )
        )

    # --- filters ------------------------------------------------------------
    if category:
        stmt = stmt.where(Hotel.category == category)
    if min_rating is not None:
        stmt = stmt.where(Hotel.rating >= min_rating)

    # --- price filters & sorting use each hotel's minimum room price ---------
    price_subq = None
    needs_price = (
        min_price is not None or max_price is not None or sort in ("price_asc", "price_desc")
    )
    if needs_price:
        price_subq = (
            select(Room.hotel_id, func.min(Room.price_per_night).label("min_price"))
            .group_by(Room.hotel_id)
            .subquery()
        )
        stmt = stmt.join(price_subq, price_subq.c.hotel_id == Hotel.id, isouter=True)
        if min_price is not None:
            stmt = stmt.where(price_subq.c.min_price >= min_price)
        if max_price is not None:
            stmt = stmt.where(price_subq.c.min_price <= max_price)

    # --- sorting -------------------------------------------------------------
    if sort == "price_asc":
        stmt = stmt.order_by(price_subq.c.min_price.asc())
    elif sort == "price_desc":
        stmt = stmt.order_by(price_subq.c.min_price.desc())
    elif sort == "rating":
        stmt = stmt.order_by(Hotel.rating.desc(), Hotel.review_count.desc())
    else:  # popularity (default)
        stmt = stmt.order_by(Hotel.is_featured.desc(), Hotel.review_count.desc(), Hotel.rating.desc())

    # --- pagination ----------------------------------------------------------
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    hotels = db.scalars(stmt.offset((page - 1) * page_size).limit(page_size)).all()

    items = [HotelListItem.model_validate(h) for h in hotels]
    # price_from comes from the property, not a column → fill explicitly
    for item, hotel in zip(items, hotels):
        item.price_from = hotel.price_from

    return PaginatedResponse[HotelListItem](
        total=total, page=page, page_size=page_size, items=items
    )


# ---------------------------------------------------------------------------
# GET /api/hotels/{id} — detail page with rooms
# ---------------------------------------------------------------------------
@router.get("/hotels/{hotel_id}", response_model=HotelDetail)
def get_hotel(hotel_id: int, db: Session = Depends(get_db)):
    hotel = db.scalar(
        select(Hotel)
        .where(Hotel.id == hotel_id, Hotel.is_active.is_(True))
        .options(selectinload(Hotel.rooms))
    )
    if hotel is None:
        raise NotFoundError("Hotel not found. It may have been removed (demo data).")

    detail = HotelDetail.model_validate(hotel)
    detail.price_from = hotel.price_from
    detail.rooms = [r for r in hotel.rooms if r.is_active]
    return detail


# ---------------------------------------------------------------------------
# Reviews
# ---------------------------------------------------------------------------
@router.get("/hotels/{hotel_id}/reviews", response_model=list[ReviewOut])
def list_reviews(hotel_id: int, db: Session = Depends(get_db)):
    if db.get(Hotel, hotel_id) is None:
        raise NotFoundError("Hotel not found.")
    reviews = db.scalars(
        select(Review).where(Review.hotel_id == hotel_id).order_by(Review.created_at.desc())
    ).all()
    return [
        ReviewOut(
            id=r.id,
            user_name=r.user.full_name if r.user else "Guest",
            rating=r.rating,
            comment=r.comment,
            created_at=r.created_at,
        )
        for r in reviews
    ]


@router.post("/hotels/{hotel_id}/reviews", response_model=ReviewOut, status_code=201)
def create_review(
    hotel_id: int,
    payload: ReviewIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Leave a rating + comment (logged-in users only)."""
    hotel = db.get(Hotel, hotel_id)
    if hotel is None:
        raise NotFoundError("Hotel not found.")

    review = Review(hotel_id=hotel_id, user_id=user.id, rating=payload.rating, comment=payload.comment.strip())
    db.add(review)
    db.commit()
    db.refresh(review)

    # keep the denormalised rating snapshot roughly in sync (demo-grade)
    stats = db.execute(
        select(func.avg(Review.rating), func.count(Review.id)).where(Review.hotel_id == hotel_id)
    ).one()
    hotel.rating = round(float(stats[0] or 0), 1)
    hotel.review_count = int(stats[1])
    db.commit()

    return ReviewOut(
        id=review.id, user_name=user.full_name, rating=review.rating,
        comment=review.comment, created_at=review.created_at,
    )
