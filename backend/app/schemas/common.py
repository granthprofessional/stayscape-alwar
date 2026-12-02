"""
schemas/common.py — Shared response shapes (Step 2).

Standard envelopes used by every endpoint:

  Success message : {"success": true, "message": "..."}
  Error           : {"success": false, "error": {...}}      (see core/exceptions.py)
  Paginated list  : {"success": true, "total": n, "page": n, "page_size": n, "items": [...]}
"""

from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class SuccessMessage(BaseModel):
    success: bool = True
    message: str


class ErrorBody(BaseModel):
    code: str
    message: str
    details: list | None = None


class ErrorResponse(BaseModel):
    success: bool = False
    error: ErrorBody


class PaginatedResponse(BaseModel, Generic[T]):
    success: bool = True
    total: int
    page: int
    page_size: int
    items: list[T]
