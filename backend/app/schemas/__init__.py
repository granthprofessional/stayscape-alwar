"""
schemas/__init__.py — Re-exports for convenient importing.

Usage in routes:

    from app.schemas import SuccessMessage, PaginatedResponse
"""

from app.schemas.common import ErrorBody, ErrorResponse, PaginatedResponse, SuccessMessage

__all__ = ["SuccessMessage", "PaginatedResponse", "ErrorBody", "ErrorResponse"]
