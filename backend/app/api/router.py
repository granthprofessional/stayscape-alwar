"""
api/router.py — Aggregates every feature router under the /api prefix (Step 2).

As we build each feature we add ONE line here:

    from app.api.routes import auth          # Step 4
    api_router.include_router(auth.router, prefix="/auth")

Registering routers here (instead of in main.py) keeps main.py clean and
guarantees all endpoints live under /api/... with consistent docs tags.
"""

from fastapi import APIRouter

from app.api.routes import system
from app.core.exceptions import NotFoundError

# All API endpoints hang off this router: /api/...
api_router = APIRouter(prefix="/api")

# --- system ---------------------------------------------------------------
api_router.include_router(system.router)

# --- feature routers (added in later steps) -------------------------------
from app.api.routes import admin                                         # noqa: E402
from app.api.routes import auth                                          # noqa: E402
from app.api.routes import bookings                                      # noqa: E402
from app.api.routes import hotels                                        # noqa: E402
from app.api.routes import payments                                      # noqa: E402
from app.api.routes import wishlist                                      # noqa: E402

api_router.include_router(auth.router, prefix="/auth")                   # Step 4
api_router.include_router(hotels.router)                                 # Step 5 (/api/hotels, /api/categories)
api_router.include_router(wishlist.router)                               # Step 8 (/api/wishlist)
api_router.include_router(bookings.router)                               # Step 9 (/api/bookings, /api/quotes)
api_router.include_router(payments.router)                               # Step 10 (/api/payments)
api_router.include_router(admin.router)                                  # Step 12 (/api/admin)


# ---------------------------------------------------------------------------
# Catch-all: unknown /api/... paths return our standard JSON 404 instead of
# falling through to the static frontend. Registered last so it never shadows
# real endpoints.
# ---------------------------------------------------------------------------
@api_router.api_route(
    "/{full_path:path}",
    methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    include_in_schema=False,
)
async def api_not_found(full_path: str):
    raise NotFoundError(f"API endpoint '/api/{full_path}' does not exist")
