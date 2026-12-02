"""Assign local photos (frontend/assets/hotels/pool-*.jpg) to hotels & rooms.
Idempotent — safe to run again."""
import json, sys, pathlib
sys.path.insert(0, "backend")

from sqlalchemy import select
from app.db.session import SessionLocal
from app.models import Hotel, Room

A = "/assets/hotels/pool-"
def p(n): return f"{A}{n:02d}.jpg"

# slug -> (hero, [gallery extras], room)
MAP = {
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

# verify all files exist
missing = []
for hero, extras, room in MAP.values():
    for n in [hero, room] + extras:
        if not pathlib.Path(f"frontend/assets/hotels/pool-{n:02d}.jpg").exists():
            missing.append(n)
if missing:
    print("MISSING FILES:", missing); sys.exit(1)

db = SessionLocal()
try:
    hotels = db.scalars(select(Hotel)).all()
    rooms = db.scalars(select(Room)).all()
    up_h = up_r = 0
    for h in hotels:
        m = MAP.get(h.slug)
        if not m: continue
        hero, extras, _ = m
        h.image = p(hero)
        h.images = [p(hero)] + [p(x) for x in extras]
        up_h += 1
    # one room type per hotel gets the assigned photo; others get related pool shots
    seen = {}
    for r in rooms:
        m = MAP.get(r.hotel.slug if r.hotel else "")
        if not m: continue
        hero, extras, room_n = m
        idx = seen.get(r.hotel.slug, 0); seen[r.hotel.slug] = idx + 1
        r.image = p(room_n if idx == 0 else extras[idx % len(extras)])
        up_r += 1
    db.commit()
    print(f"UPDATED hotels={up_h} rooms={up_r}")
    for h in hotels[:3]:
        print(" ", h.slug, "->", h.image, h.images)
finally:
    db.close()
