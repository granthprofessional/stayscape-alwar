"""
api/routes/system.py — System endpoints (Step 2).

  GET /api/health   → liveness check used by the frontend & tests
"""

from fastapi import APIRouter

from app.core.config import settings

router = APIRouter(tags=["system"])


@router.get("/health")
def health_check():
    """Simple health probe — confirms the API process is running."""
    return {
        "status": "ok",
        "service": settings.project_name,
        "version": "0.1.0",
        "demo_only": settings.demo_mode,
    }
