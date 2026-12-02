"""
core/deps.py — FastAPI dependencies for authentication & authorisation (Step 4).

Used as route parameters:

    @router.get("/me")
    def me(user: User = Depends(get_current_user)):      # any logged-in user
        ...

    @router.get("/admin/stats")
    def stats(user: User = Depends(get_admin_user)):     # admin only
        ...
"""

from fastapi import Depends, Header
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models import User


def _extract_token(authorization: str | None, x_access_token: str | None) -> str:
    """Accept either 'Authorization: Bearer <jwt>' or 'X-Access-Token: <jwt>'."""
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    if x_access_token:
        return x_access_token.strip()
    raise UnauthorizedError("Missing authentication token. Please log in.")


def get_current_user(
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
    x_access_token: str | None = Header(default=None, alias="X-Access-Token"),
) -> User:
    """Resolve the logged-in user from the JWT, or raise 401."""
    token = _extract_token(authorization, x_access_token)
    payload = decode_access_token(token)

    user = db.get(User, int(payload.get("sub", 0)))
    if user is None:
        raise UnauthorizedError("Account not found. Please log in again.")
    if not user.is_active:
        raise ForbiddenError("This account has been deactivated.")
    return user


def get_admin_user(user: User = Depends(get_current_user)) -> User:
    """Require the current user to have the admin role (else 403)."""
    if user.role != "admin":
        raise ForbiddenError("Admin access required.")
    return user


def get_optional_user(
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
    x_access_token: str | None = Header(default=None, alias="X-Access-Token"),
) -> User | None:
    """Like get_current_user but returns None instead of raising (public routes)."""
    try:
        token = _extract_token(authorization, x_access_token)
        payload = decode_access_token(token)
    except (UnauthorizedError, Exception):
        return None
    return db.get(User, int(payload.get("sub", 0)))
