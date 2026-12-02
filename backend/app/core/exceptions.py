"""
core/exceptions.py — Custom exceptions + global error handlers (Step 2).

Every error the API returns uses ONE consistent JSON shape:

    {
      "success": false,
      "error": {
        "code": "not_found",
        "message": "Hotel not found",
        "details": null          // optional list of field errors
      }
    }

Raise these anywhere in routes/services:

    raise NotFoundError("Hotel not found")
"""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

logger = logging.getLogger("stayscape.errors")


# ---------------------------------------------------------------------------
# Application exceptions
# ---------------------------------------------------------------------------
class AppException(Exception):
    """Base class for all controlled (expected) API errors."""

    status_code: int = 400
    code: str = "bad_request"
    default_message: str = "Bad request"

    def __init__(self, message: str | None = None, details: list | None = None):
        self.message = message or self.default_message
        self.details = details
        super().__init__(self.message)


class BadRequestError(AppException):
    status_code = 400
    code = "bad_request"
    default_message = "Invalid request"


class UnauthorizedError(AppException):
    status_code = 401
    code = "unauthorized"
    default_message = "Authentication required"


class ForbiddenError(AppException):
    status_code = 403
    code = "forbidden"
    default_message = "You do not have permission to perform this action"


class NotFoundError(AppException):
    status_code = 404
    code = "not_found"
    default_message = "Resource not found"


class ConflictError(AppException):
    status_code = 409
    code = "conflict"
    default_message = "Resource already exists"


class ServiceUnavailableError(AppException):
    status_code = 503
    code = "service_unavailable"
    default_message = "Service temporarily unavailable"


# ---------------------------------------------------------------------------
# Handlers
# ---------------------------------------------------------------------------
def _error_payload(code: str, message: str, details: list | None = None) -> dict:
    return {"success": False, "error": {"code": code, "message": message, "details": details}}


def register_exception_handlers(app: FastAPI) -> None:
    """Attach global exception handlers to the FastAPI app."""

    @app.exception_handler(AppException)
    async def handle_app_exception(request: Request, exc: AppException) -> JSONResponse:
        # 4xx are expected — log at warning, not error
        logger.warning("%s %s → %s (%s)", request.method, request.url.path, exc.status_code, exc.message)
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_payload(exc.code, exc.message, exc.details),
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        details = [
            {
                "field": ".".join(str(part) for part in err.get("loc", []) if part != "body"),
                "message": err.get("msg", "Invalid value"),
            }
            for err in exc.errors()
        ]
        logger.warning("%s %s → 422 validation error", request.method, request.url.path)
        return JSONResponse(
            status_code=422,
            content=_error_payload("validation_error", "Please correct the highlighted fields", details),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        # Unexpected bug → full traceback in server log, generic message to client
        logger.exception("Unhandled error on %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=500,
            content=_error_payload("internal_error", "Something went wrong on our side. Please try again."),
        )
