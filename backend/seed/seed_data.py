"""
seed/seed_data.py — Sample demo data for Stayscape Alwar (Steps 5 & 9).

WHAT IT CREATES (all fictional / demo only):
  * admin account     → admin@stayscape.demo  / Admin@123
  * demo user         → demo@stayscape.demo   / Demo@123
  * 12 hotels in & around Alwar, Rajasthan (4 categories)
  * 2–4 room types per hotel with prices & inventory
  * demo reviews from sample users

Run from backend/:
    ../venv/bin/python -m seed.seed_data

Idempotent: running it twice does NOT duplicate data.
"""

import random
from datetime import datetime, timedelta

from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import Booking, Hotel, Review, Room, User

# ---------------------------------------------------------------------------
# Sample hotels — fictional properties named after Alwar landmarks
# (demo data only: no real hotels, partnerships or reservations)
# ---------------------------------------------------------------------------
HOTELS = [
    {
        "name": "Bala Qila Heritage Haveli",
        "slug": "bala-qila-heritage-haveli",
        "category": "heritage",
        "description": (
            "A restored 19th-century haveli at the foot of Alwar's Bala Qila fort. "
            "Hand-carved jharokhas, courtyard dining and a rooftop café overlooking the city walls. "
            "An ideal base for exploring Alwar's forts and bazaars."
        ),
        "address": "Fort Road, Near Bala Qila, Alwar",
        "lat": 27.5660, "lng": 76.6510,
        "rating": 4.7, "review_count": 186, "featured": True,
        "amenities": ["Free WiFi", "Rooftop Café", "Heritage Décor", "Airport Pickup", "Room Service", "Power Backup"],
        "rooms": [
            {"name": "Heritage King Suite", "price": 6500, "capacity": 3, "bed_type": "1 King Bed", "total_rooms": 6},
            {"name": "Haveli Deluxe Room", "price": 4800, "capacity": 2, "bed_type": "1 Queen Bed", "total_rooms": 10},
            {"name": "Courtyard Twin Room", "price": 3600, "capacity": 2, "bed_type": "2 Single Beds", "total_rooms": 8},
        ],
    },
    {
        "name": "Kesroli Hill Fort Retreat",
        "slug": "kesroli-hill-fort-retreat",
        "category": "heritage",
        "description": (
            "Nestled on a rocky ridge in the Alwar countryside, this fort retreat offers "
            "panoramic views, heritage suites, a swimming pool and guided village walks. "
            "An ideal base for exploring the Aravalli hills."
        ),
        "address": "Kesroli Road, Alwar District, Rajasthan",
        "lat": 27.7930, "lng": 76.5460,
        "rating": 4.8, "review_count": 241, "featured": True,
        "amenities": ["Swimming Pool", "Free WiFi", "Spa", "Restaurant", "Bonfire", "Nature Trails"],
        "rooms": [
            {"name": "Fort Royal Suite", "price": 8200, "capacity": 3, "bed_type": "1 King Bed", "total_rooms": 4},
            {"name": "Rampart Deluxe", "price": 5900, "capacity": 2, "bed_type": "1 Queen Bed", "total_rooms": 8},
        ],
    },
    {
        "name": "Tijara Fort Palace Stay",
        "slug": "tijara-fort-palace-stay",
        "category": "heritage",
        "description": (
            "A cliff-top palace stay with marble floors, royal furniture and sunset points. "
            "One of the most loved stays in the district."
        ),
        "address": "Tijara Fort Road, Alwar District, Rajasthan",
        "lat": 27.7650, "lng": 76.8180,
        "rating": 4.9, "review_count": 312, "featured": True,
        "amenities": ["Heritage Rooms", "Palace Restaurant", "Free WiFi", "Bonfire", "Cycling", "Concierge"],
        "rooms": [
            {"name": "Maharaja Palace Suite", "price": 9500, "capacity": 4, "bed_type": "1 King Bed", "total_rooms": 3},
            {"name": "Royal Chamber", "price": 6800, "capacity": 2, "bed_type": "1 Queen Bed", "total_rooms": 6},
            {"name": "Palace Standard Room", "price": 4500, "capacity": 2, "bed_type": "1 Queen Bed", "total_rooms": 8},
        ],
    },
    {
        "name": "Siliserh Lake Resort",
        "slug": "siliserh-lake-resort",
        "category": "resort",
        "description": (
            "Lakeside cottages on the Siliserh reservoir with boating, sunrise point and a "
            "multi-cuisine restaurant. A favourite pick for weekend getaways."
        ),
        "address": "Siliserh Lake Road, Alwar, Rajasthan",
        "lat": 27.5420, "lng": 76.5890,
        "rating": 4.5, "review_count": 158, "featured": True,
        "amenities": ["Lake View", "Boating", "Swimming Pool", "Free WiFi", "Restaurant", "Kids Play Area"],
        "rooms": [
            {"name": "Lake View Cottage", "price": 5400, "capacity": 3, "bed_type": "1 King Bed", "total_rooms": 8},
            {"name": "Garden Villa", "price": 4200, "capacity": 4, "bed_type": "1 King + 1 Single", "total_rooms": 10},
            {"name": "Standard Non-AC Room", "price": 2600, "capacity": 2, "bed_type": "1 Queen Bed", "total_rooms": 12},
        ],
    },
    {
        "name": "Sariska Wilderness Resort",
        "slug": "sariska-wilderness-resort",
        "category": "resort",
        "description": (
            "A jungle-edge resort near Sariska Tiger Reserve with safari bookings, "
            "bonfire evenings and family lawns. Safari packages available on request."
        ),
        "address": "Alwar–Sariska Road, Rajasthan",
        "lat": 27.4610, "lng": 76.7290,
        "rating": 4.6, "review_count": 204, "featured": False,
        "amenities": ["Safari Desk", "Bonfire", "Swimming Pool", "Free WiFi", "Restaurant", "24x7 Reception"],
        "rooms": [
            {"name": "Jungle Deluxe Cottage", "price": 7900, "capacity": 3, "bed_type": "1 King Bed", "total_rooms": 6},
            {"name": "Family Suite", "price": 6200, "capacity": 5, "bed_type": "2 Double Beds", "total_rooms": 6},
            {"name": "Camp Tent", "price": 3200, "capacity": 2, "bed_type": "1 Double Bed", "total_rooms": 10},
        ],
    },
    {
        "name": "Green Valley Resort Alwar",
        "slug": "green-valley-resort-alwar",
        "category": "resort",
        "description": (
            "A quiet family resort on the city outskirts with a pool, lawns and banquet hall. "
            "A peaceful getaway for families."
        ),
        "address": "Neemrana Road, Alwar, Rajasthan",
        "lat": 27.6120, "lng": 76.6010,
        "rating": 4.3, "review_count": 97, "featured": False,
        "amenities": ["Swimming Pool", "Lawns", "Free WiFi", "Restaurant", "Parking", "Banquet Hall"],
        "rooms": [
            {"name": "Valley Deluxe Room", "price": 4500, "capacity": 3, "bed_type": "1 King Bed", "total_rooms": 10},
            {"name": "Standard AC Room", "price": 3100, "capacity": 2, "bed_type": "1 Queen Bed", "total_rooms": 14},
        ],
    },
    {
        "name": "Vinay Vilas Palace Boutique",
        "slug": "vinay-vilas-palace-boutique",
        "category": "mid-range",
        "description": (
            "Boutique rooms in a converted townhouse near the City Palace (Vinay Vilas), "
            "walking distance to Sita Mata bazaar. A favourite among couples and solo travellers."
        ),
        "address": "City Palace Road, Alwar, Rajasthan",
        "lat": 27.5560, "lng": 76.6550,
        "rating": 4.4, "review_count": 142, "featured": False,
        "amenities": ["Free WiFi", "AC Rooms", "Restaurant", "Laundry", "Power Backup"],
        "rooms": [
            {"name": "Palace Deluxe Room", "price": 3800, "capacity": 2, "bed_type": "1 King Bed", "total_rooms": 8},
            {"name": "Executive Twin Room", "price": 3000, "capacity": 2, "bed_type": "2 Single Beds", "total_rooms": 10},
        ],
    },
    {
        "name": "Laxman Garh Haveli",
        "slug": "laxman-garh-haveli",
        "category": "mid-range",
        "description": (
            "Traditional haveli-style stay with a courtyard, regional Rajasthani thali "
            "and cozy rooms. Walking distance to the City Palace and local markets."
        ),
        "address": "Laxman Garh Road, Alwar, Rajasthan",
        "lat": 27.5440, "lng": 76.6220,
        "rating": 4.2, "review_count": 88, "featured": False,
        "amenities": ["Free WiFi", "Pure Veg Restaurant", "Courtyard", "Parking", "24x7 Reception"],
        "rooms": [
            {"name": "Haveli Queen Room", "price": 3200, "capacity": 2, "bed_type": "1 Queen Bed", "total_rooms": 9},
            {"name": "Family Room", "price": 4100, "capacity": 4, "bed_type": "1 King + 1 Single", "total_rooms": 6},
        ],
    },
    {
        "name": "Rajputana Residency Alwar",
        "slug": "rajputana-residency-alwar",
        "category": "mid-range",
        "description": (
            "A modern business hotel near the bus stand with meeting rooms, "
            "in-house dining and quick check-in. Popular with business travellers."
        ),
        "address": "Station Road, Alwar, Rajasthan",
        "lat": 27.5490, "lng": 76.6430,
        "rating": 4.1, "review_count": 121, "featured": False,
        "amenities": ["Free WiFi", "AC Rooms", "Restaurant", "Conference Hall", "Parking"],
        "rooms": [
            {"name": "Executive King Room", "price": 3400, "capacity": 2, "bed_type": "1 King Bed", "total_rooms": 8},
            {"name": "Business Twin Room", "price": 2800, "capacity": 2, "bed_type": "2 Single Beds", "total_rooms": 12},
            {"name": "Standard Room", "price": 2400, "capacity": 2, "bed_type": "1 Queen Bed", "total_rooms": 14},
        ],
    },
    {
        "name": "Alwar City Lights Hotel",
        "slug": "alwar-city-lights-hotel",
        "category": "budget",
        "description": (
            "Clean, affordable rooms in the heart of the old city, close to Thana Gate "
            "and local markets. Great value for budget travellers."
        ),
        "address": "Thana Gate Bazaar, Alwar, Rajasthan",
        "lat": 27.5580, "lng": 76.6370,
        "rating": 3.9, "review_count": 76, "featured": False,
        "amenities": ["Free WiFi", "24x7 Reception", "Power Backup", "Daily Housekeeping"],
        "rooms": [
            {"name": "Budget Double Room", "price": 1200, "capacity": 2, "bed_type": "1 Double Bed", "total_rooms": 12},
            {"name": "Single Room", "price": 900, "capacity": 1, "bed_type": "1 Single Bed", "total_rooms": 8},
        ],
    },
    {
        "name": "Mojor Lake View Guest House",
        "slug": "mojor-lake-view-guest-house",
        "category": "budget",
        "description": (
            "Simple guest house beside Mojor Lake with shared garden, "
            "kitchenette and lake sunsets. A quiet spot to catch lake sunsets."
        ),
        "address": "Mojor Lake Road, Alwar, Rajasthan",
        "lat": 27.5780, "lng": 76.6170,
        "rating": 3.8, "review_count": 54, "featured": False,
        "amenities": ["Lake View", "Free WiFi", "Garden", "Kitchen"],
        "rooms": [
            {"name": "Lake View Room", "price": 1600, "capacity": 2, "bed_type": "1 Queen Bed", "total_rooms": 5},
            {"name": "Standard Room", "price": 1000, "capacity": 2, "bed_type": "1 Double Bed", "total_rooms": 7},
        ],
    },
    {
        "name": "Railway Inn Alwar",
        "slug": "railway-inn-alwar",
        "category": "budget",
        "description": (
            "Pocket-friendly rooms a minute from Alwar railway station — "
            "ideal for short transit stays. Perfect for short transit stays."
        ),
        "address": "Station Road, Near Railway Crossing, Alwar",
        "lat": 27.5460, "lng": 76.6390,
        "rating": 3.7, "review_count": 63, "featured": False,
        "amenities": ["Free WiFi", "24x7 Reception", "Luggage Storage", "Power Backup"],
        "rooms": [
            {"name": "Non-AC Double Room", "price": 950, "capacity": 2, "bed_type": "1 Double Bed", "total_rooms": 10},
            {"name": "AC Single Room", "price": 1300, "capacity": 1, "bed_type": "1 Single Bed", "total_rooms": 6},
        ],
    },
]

# Sample demo users (fictional identities)
DEMO_USERS = [
    ("Demo User", "demo@stayscape.demo", "Demo@123", "9876543210"),
    ("Priya Verma", "priya@demo.com", "Demo@123", "9876501234"),
    ("Rohan Mehta", "rohan@demo.com", "Demo@123", "9123456780"),
]

REVIEWS = [
    (5, "Amazing heritage vibes and the rooftop view of Bala Qila was stunning. Booking was smooth!"),
    (4, "Clean rooms, polite staff. Food could have been better but overall a great stay."),
    (5, "Perfect weekend getaway — lake view was beautiful. Highly recommended."),
    (4, "Good value for money in Alwar. Booking flow on this site was easy to use."),
    (3, "Decent budget option, rooms are small but the location is central."),
    (4, "Pool and lawns were well maintained. Kids loved the resort."),
    (5, "Royal feel at a mid-range price. Would visit again with family."),
    (4, "Wi-Fi was fast and check-in took two minutes. Nice property."),
]

IMAGE_BASE = "https://picsum.photos/seed"

# slug -> (hero photo #, [gallery extras], room photo #) — same mapping as
# assign_photos.py so fresh (cloud) databases get the real bundled photos.
PHOTO_MAP = {
    "bala-qila-heritage-haveli":   (13, [41, 46], 44),
    "kesroli-hill-fort-retreat":   (8,  [31, 47], 26),
    "tijara-fort-palace-stay":     (12, [45, 42], 3),
    "siliserh-lake-resort":        (34, [2, 43], 14),
    "sariska-wilderness-resort":   (10, [15, 27], 16),
    "green-valley-resort-alwar":   (35, [5, 37], 28),
    "vinay-vilas-palace-boutique": (33, [7, 22], 20),
    "laxman-garh-haveli":          (1,  [23, 48], 36),
    "rajputana-residency-alwar":   (6,  [17, 21], 19),
    "alwar-city-lights-hotel":     (30, [32, 18], 29),
    "mojor-lake-view-guest-house": (9,  [43, 49], 4),
    "railway-inn-alwar":           (39, [40, 45], 38),
}


def _img(key: str, width: int = 900, height: int = 600) -> str:
    """Local photo for a hotel/gallery/room key; falls back to a placeholder."""
    import re
    m = re.match(r"^(.*?)(-room(?:-\d+)?|-[123])$", key)
    base, suffix = (m.group(1), m.group(2)) if m else (key, None)
    photo = PHOTO_MAP.get(base)
    if photo:
        hero, extras, room = photo
        if suffix is None:
            n = hero
        elif suffix.startswith("-room"):
            idx = 0 if suffix == "-room" else int(suffix.rsplit("-", 1)[-1])
            n = room if idx == 0 else extras[(idx - 1) % len(extras)]
        else:  # gallery slot 1..3 -> [hero, extra1, extra2]
            n = [hero, extras[0], extras[1]][int(suffix[1:]) - 1]
        return f"/assets/hotels/pool-{n:02d}.jpg"
    return f"{IMAGE_BASE}/{key}/{width}/{height}"


def seed() -> None:
    # Ensure tables exist (also happens at server startup)
    from app.db.base import Base
    from app.db.session import engine
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        # --- users -------------------------------------------------------
        def get_or_create_user(email: str, name: str, pwd: str, phone: str, role: str) -> User:
            user = db.scalar(select(User).where(User.email == email))
            if user is None:
                user = User(
                    email=email, password_hash=hash_password(pwd),
                    full_name=name, phone=phone, role=role,
                )
                db.add(user)
                db.flush()
            return user

        admin = get_or_create_user("admin@stayscape.demo", "Admin Stayscape", "Admin@123", "9000000001", "admin")
        demo_users = [get_or_create_user(email, name, pwd, phone, "user") for name, email, pwd, phone in DEMO_USERS]

        # --- hotels & rooms --------------------------------------------
        created = 0
        for data in HOTELS:
            hotel = db.scalar(select(Hotel).where(Hotel.slug == data["slug"]))
            if hotel is None:
                hotel = Hotel(
                    name=data["name"],
                    slug=data["slug"],
                    description=data["description"],
                    category=data["category"],
                    address=data["address"],
                    city="Alwar",
                    state="Rajasthan",
                    latitude=data["lat"],
                    longitude=data["lng"],
                    rating=data["rating"],
                    review_count=data["review_count"],
                    image=_img(data["slug"]),
                    images=[_img(f"{data['slug']}-{i}") for i in range(1, 4)],
                    amenities=data["amenities"],
                    is_featured=data["featured"],
                )
                db.add(hotel)
                db.flush()
                created += 1

                for ri, room in enumerate(data["rooms"]):
                    db.add(Room(
                        hotel_id=hotel.id,
                        name=room["name"],
                        description=f"{room['name']} at {hotel.name} — thoughtfully designed for a comfortable stay.",
                        price_per_night=room["price"],
                        capacity=room["capacity"],
                        bed_type=room["bed_type"],
                        total_rooms=room["total_rooms"],
                        image=_img(f"{hotel.slug}-room-{ri}"),
                        amenities=["Free WiFi", "AC", "Attached Bathroom", "TV"],
                    ))

        # --- demo reviews (if none yet) --------------------------------
        if db.query(Review).count() == 0:
            hotels = db.scalars(select(Hotel)).all()
            rng = random.Random(42)
            for hotel in hotels:
                for rating, comment in rng.sample(REVIEWS, k=3):
                    db.add(Review(
                        hotel_id=hotel.id,
                        user_id=rng.choice(demo_users).id,
                        rating=rating,
                        comment=comment,
                    ))

        # --- demo coupons -------------------------------------------------
        from app.models import Coupon
        COUPONS = [
            ("WELCOME10", 10, 1000, 0, "Welcome offer — flat 10% off for new guests"),
            ("FESTIVE15", 15, 1500, 3000, "Festival sale — 15% off on stays above ₹1,500"),
            ("STUDENT20", 20, 2000, 5000, "Student special — 20% off for students"),
        ]
        for code, pct, cap, min_amt, desc in COUPONS:
            if db.scalar(select(Coupon).where(Coupon.code == code)) is None:
                db.add(Coupon(code=code, discount_percent=pct, max_discount=cap,
                              min_amount=min_amt, description=desc))

        # --- demo bookings + simulated payments (so dashboards have data) ---
        if db.query(Booking).count() == 0:
            rooms = db.scalars(select(Room)).all()
            specs = [
                (demo_users[0], 0, 2, "confirmed", "upi", "simulated_success"),
                (demo_users[1], 3, 1, "confirmed", "card", "simulated_success"),
                (demo_users[2], 7, 3, "pending", "upi", None),
                (demo_users[0], 10, 4, "cancelled", "upi", "refunded"),
            ]
            from app.models import Payment as PaymentModel
            for user, room_offset, day_offset, status, method, pay_status in specs:
                room = rooms[room_offset % len(rooms)]
                ci = datetime.utcnow() + timedelta(days=day_offset)
                co = ci + timedelta(days=2)
                nights = (co.date() - ci.date()).days
                total = round(room.price_per_night * nights, 2)
                ref = f"SA-{datetime.utcnow().year}-{db.query(Booking).count() + 1:04d}"
                booking = Booking(
                    reference=ref, user_id=user.id, hotel_id=room.hotel_id, room_id=room.id,
                    check_in=ci, check_out=co, nights=nights, guests=2, rooms_count=1,
                    total_amount=total, status=status,
                )
                db.add(booking)
                db.flush()
                if pay_status:
                    db.add(PaymentModel(
                        booking_id=booking.id, amount=total, method=method,
                        status=pay_status, transaction_id=f"TXN-{ref[-4:]}{room.id:02d}X",
                        demo_only=True,
                    ))

        db.commit()
        print(f"SEED_DONE | hotels={db.query(Hotel).count()} | rooms={db.query(Room).count()} | "
              f"bookings={db.query(Booking).count()} | coupons=3 | "
              f"logins: admin@stayscape.demo / demo@stayscape.demo (Demo@123)")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
