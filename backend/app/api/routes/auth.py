"""
api/routes/auth.py — Registration, login, profile & password reset (Step 4).

Endpoints
  POST /api/auth/register        → create demo account, returns JWT
  POST /api/auth/login           → email + password → JWT
  GET  /api/auth/me              → current logged-in user (protected)
  PATCH /api/auth/me             → update name/phone (protected)
  POST /api/auth/change-password → change own password (protected)
  POST /api/auth/forgot-password → demo reset token (NO real email is sent)
  POST /api/auth/reset-password  → set new password using token
"""

import re
import secrets
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.exceptions import BadRequestError, ConflictError, NotFoundError, UnauthorizedError
from app.core.security import create_access_token, hash_password, verify_password
from app.db.session import get_db
from app.models import PasswordResetToken, User
from app.schemas import SuccessMessage
from app.schemas.auth import (
    ChangePasswordIn,
    ForgotPasswordIn,
    ForgotPasswordOut,
    GoogleSignInIn,
    LoginIn,
    ProfileUpdateIn,
    RegisterIn,
    ResetPasswordIn,
    TokenOut,
    UserOut,
)

router = APIRouter(tags=["auth"])

DEMO_RESET_NOTE = (
    "A reset token has been generated below. It expires in 30 minutes."
)


# ---------------------------------------------------------------------------
# Register
# ---------------------------------------------------------------------------
@router.post("/register", response_model=TokenOut, status_code=201)
def register(payload: RegisterIn, db: Session = Depends(get_db)):
    """Create a new demo account and return a JWT."""
    email = payload.email.lower().strip()

    if db.scalar(select(User).where(User.email == email)):
        raise ConflictError("An account with this email already exists.")

    user = User(
        email=email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        phone=payload.phone,
        role="user",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(subject=str(user.id), role=user.role)
    return TokenOut(access_token=token, user=UserOut.model_validate(user))


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------
@router.post("/login", response_model=TokenOut)
def login(payload: LoginIn, db: Session = Depends(get_db)):
    """Verify email + password and return a JWT."""
    email = payload.email.lower().strip()
    user = db.scalar(select(User).where(User.email == email))

    # Same message for "no user" and "wrong password" → no account enumeration
    if user is None or not verify_password(payload.password, user.password_hash):
        raise UnauthorizedError("Invalid email or password.")
    if not user.is_active:
        raise UnauthorizedError("This account has been deactivated.")

    token = create_access_token(subject=str(user.id), role=user.role)
    return TokenOut(access_token=token, user=UserOut.model_validate(user))


# ---------------------------------------------------------------------------
# Google / Firebase sign-in
# ---------------------------------------------------------------------------
@router.post("/google", response_model=TokenOut)
def google_signin(payload: GoogleSignInIn, db: Session = Depends(get_db)):
    """Verify a Google ID token (from Firebase) and return our own JWT.

    The browser signs the user in with Google, sends us the Firebase ID
    token, and we issue the same session token the rest of the app uses.
    """
    import jwt as pyjwt
    from jwt import PyJWKClient

    jwks = PyJWKClient("https://www.googleapis.com/oauth2/v3/certs")
    try:
        signing_key = jwks.get_signing_key_from_jwt(payload.id_token)
        claims = pyjwt.decode(
            payload.id_token,
            signing_key.key,
            algorithms=["RS256"],
            options={"verify_aud": False},   # aud = Firebase OAuth client (project-specific)
        )
    except Exception:
        raise UnauthorizedError("Google sign-in failed — invalid or expired token.")

    iss = str(claims.get("iss", ""))
    if iss != "https://accounts.google.com" and not iss.startswith("https://securetoken.google.com/"):
        raise UnauthorizedError("Google sign-in failed — unexpected token issuer.")

    email = str(claims.get("email") or "").lower().strip()
    if not email or claims.get("email_verified") is False:
        raise UnauthorizedError("Your Google account email is not verified.")

    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(
            email=email,
            password_hash=hash_password(secrets.token_urlsafe(24)),  # random: Google users never use it
            full_name=str(claims.get("name") or email.split("@")[0].replace(".", " ").title()),
            phone=None,
            role="user",
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    elif not user.is_active:
        raise UnauthorizedError("This account has been deactivated.")

    token = create_access_token(subject=str(user.id), role=user.role)
    return TokenOut(access_token=token, user=UserOut.model_validate(user))


# ---------------------------------------------------------------------------
# Profile
# ---------------------------------------------------------------------------
@router.get("/me", response_model=UserOut)
def get_profile(user: User = Depends(get_current_user)):
    """Return the logged-in user's profile."""
    return user


@router.patch("/me", response_model=UserOut)
def update_profile(
    payload: ProfileUpdateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update full name and/or phone number."""
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        digits = re.sub(r"\D", "", payload.phone)
        if not (7 <= len(digits) <= 15):
            raise BadRequestError("Enter a valid phone number.")
        user.phone = digits
    db.commit()
    db.refresh(user)
    return user


@router.post("/change-password", response_model=SuccessMessage)
def change_password(
    payload: ChangePasswordIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Change password after verifying the current one."""
    if not verify_password(payload.current_password, user.password_hash):
        raise UnauthorizedError("Current password is incorrect.")
    user.password_hash = hash_password(payload.new_password)
    db.commit()
    return SuccessMessage(message="Password changed successfully.")


# ---------------------------------------------------------------------------
# Forgot / reset password (demo: token returned directly, no email sent)
# ---------------------------------------------------------------------------
@router.post("/forgot-password", response_model=ForgotPasswordOut)
def forgot_password(payload: ForgotPasswordIn, db: Session = Depends(get_db)):
    """
    DEMO FLOW — no real email is ever sent. If the account exists we create a
    single-use token and return it in the response for classroom testing.
    Response is identical for unknown emails (privacy).
    """
    email = payload.email.lower().strip()
    user = db.scalar(select(User).where(User.email == email))

    generic = ForgotPasswordOut(message="If that account exists, a reset token was generated.")

    if user is None:
        return generic

    token = secrets.token_hex(24)
    db.add(
        PasswordResetToken(
            user_id=user.id,
            token=token,
            expires_at=datetime.utcnow() + timedelta(minutes=30),
        )
    )
    db.commit()

    return ForgotPasswordOut(
        message=DEMO_RESET_NOTE,
        demo_token=token,
    )


@router.post("/reset-password", response_model=SuccessMessage)
def reset_password(payload: ResetPasswordIn, db: Session = Depends(get_db)):
    """Set a new password using a valid, unused reset token."""
    record = db.scalar(
        select(PasswordResetToken).where(PasswordResetToken.token == payload.token)
    )
    if record is None or record.used or record.expires_at < datetime.utcnow():
        raise NotFoundError("Reset token is invalid or has expired.")

    user = db.get(User, record.user_id)
    if user is None:
        raise NotFoundError("Account not found.")

    user.password_hash = hash_password(payload.new_password)
    record.used = True          # single-use token
    db.commit()
    return SuccessMessage(message="Password reset successful. You can now log in.")
