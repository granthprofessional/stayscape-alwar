"""
core/security.py — Password hashing + JWT tokens (Step 4).

  * hash_password()   → bcrypt hash (one-way, salted — plain text never stored)
  * verify_password() → constant-time comparison
  * create_access_token() → signed JWT with expiry
  * decode_access_token() → validates signature + expiry, returns payload

Demo college project: tokens are stateless JWTs (no real email flows —
forgot-password returns the demo token directly in the API response).
"""

from datetime import datetime, timedelta, timezone

import jwt
from passlib.context import CryptContext

from app.core.config import settings
from app.core.exceptions import UnauthorizedError

# bcrypt hashing — industry standard, slow by design (12 rounds)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto", bcrypt__rounds=12)


def hash_password(password: str) -> str:
    """Return a bcrypt hash of the plain password."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Check a plain password against its stored hash."""
    try:
        return pwd_context.verify(plain_password, password_hash)
    except Exception:
        return False


def create_access_token(subject: str, role: str, expires_minutes: int | None = None) -> str:
    """
    Create a signed JWT.

    subject → user id as string
    role    → "user" | "admin" (read by deps.get_current_user)
    """
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=expires_minutes or settings.access_token_expire_minutes
    )
    payload = {
        "sub": str(subject),
        "role": role,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "demo": True,   # marks the token as college-demo issued
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    """Decode & validate a JWT. Raises UnauthorizedError on any problem."""
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except jwt.ExpiredSignatureError:
        raise UnauthorizedError("Your session has expired. Please log in again.")
    except jwt.PyJWTError:
        raise UnauthorizedError("Invalid authentication token.")
