"""
main.py — FastAPI application entry point (Step 2: backend setup).

Layout of responsibilities:
  * create_app()          → builds the app (factory pattern, easy to test)
  * lifespan              → startup/shutdown hooks (DB init added in Step 3)
  * CORS middleware       → browser access
  * request logging       → one log line per request (method, path, status, time)
  * exception handlers    → consistent JSON errors (core/exceptions.py)
  * api_router            → all /api endpoints (api/router.py)
  * static mount          → frontend served at "/" (registered last)

Run (from backend/):  uvicorn app.main:app --reload --port 8000
"""

import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.router import api_router
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging_config import setup_logging

logger = logging.getLogger("stayscape")

# stayscape-alwar/frontend
FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown hooks."""
    setup_logging()
    logger.info(
        "Starting %s v0.1.0 | demo_mode=%s | env=%s",
        settings.project_name,
        settings.demo_mode,
        settings.environment,
    )
    # Step 3: create database tables if they don't exist yet (idempotent)
    from app.db.base import Base
    from app.db.session import engine
    import app.models  # noqa: F401  — registers all tables on Base.metadata

    Base.metadata.create_all(bind=engine)
    logger.info("Database tables verified (create_all)")

    # Auto-seed: fill sample hotels/users on a fresh (cloud) database
    try:
        from sqlalchemy import select, func
        from app.models import Hotel
        from app.db.session import SessionLocal

        db = SessionLocal()
        try:
            count = db.scalar(select(func.count()).select_from(Hotel)) or 0
        finally:
            db.close()
        if count == 0:
            from seed.seed_data import seed
            seed()
            logger.info("Fresh database seeded with sample data")
    except Exception as exc:                       # never block startup on seed
        logger.warning("Auto-seed skipped: %s", exc)

    yield
    logger.info("Shutting down %s", settings.project_name)


def create_app() -> FastAPI:
    """Application factory — returns the fully configured FastAPI app."""
    app = FastAPI(
        title=settings.project_name,
        description=(
            "Hotel booking API for Stayscape Alwar. "
            "COLLEGE DEMO ONLY — all hotels, users, bookings and payments are simulated sample data."
        ),
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
    )

    # --- CORS ------------------------------------------------------------
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # --- Request logging middleware (outside-in, so it logs every request) --
    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        started = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - started) * 1000
        logger.info(
            "%s %s → %s (%.1f ms)",
            request.method,
            request.url.path,
            response.status_code,
            elapsed_ms,
        )
        return response

    # --- Error handling ---------------------------------------------------
    register_exception_handlers(app)

    # --- API routes (/api/...) -------------------------------------------
    app.include_router(api_router)

    # --- Static frontend — MUST stay last so it never shadows API routes --
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")

    return app


# Uvicorn entry point: app.main:app
app = create_app()
