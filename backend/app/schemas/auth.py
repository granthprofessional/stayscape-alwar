"""
schemas/auth.py — Request/response validation for authentication (Step 4).

Pydantic enforces: valid email, password rules, required fields.
Every field below is automatically documented in Swagger (/api/docs).
"""

import re
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator

PASSWORD_RULES = "Password must be at least 8 characters and include a letter and a number."


class RegisterIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=120, examples=["Aarav Sharma"])
    email: EmailStr = Field(examples=["aarav@demo.com"])
    password: str = Field(min_length=8, max_length=72, description=PASSWORD_RULES)
    phone: str | None = Field(default=None, max_length=20, examples=["9876543210"])

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not re.search(r"[A-Za-z]", v) or not re.search(r"\d", v):
            raise ValueError(PASSWORD_RULES)
        return v

    @field_validator("phone")
    @classmethod
    def phone_digits(cls, v: str | None) -> str | None:
        if v is None:
            return v
        digits = re.sub(r"\D", "", v)
        if not (7 <= len(digits) <= 15):
            raise ValueError("Enter a valid phone number")
        return digits


class LoginIn(BaseModel):
    email: EmailStr = Field(examples=["demo@stayscape.demo"])
    password: str = Field(min_length=1, max_length=128)


class GoogleSignInIn(BaseModel):
    """Firebase/Google ID token obtained in the browser after Google sign-in."""
    id_token: str = Field(min_length=20, max_length=4096)


class TokenOut(BaseModel):
    success: bool = True
    access_token: str
    token_type: str = "bearer"
    demo_note: str = "A reset token has been generated. It expires in 30 minutes."
    user: "UserOut"


class UserOut(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    phone: str | None = None
    role: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ProfileUpdateIn(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    phone: str | None = Field(default=None, max_length=20)


class ChangePasswordIn(BaseModel):
    current_password: str = Field(min_length=1, max_length=72)
    new_password: str = Field(min_length=8, max_length=72, description=PASSWORD_RULES)

    @field_validator("new_password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not re.search(r"[A-Za-z]", v) or not re.search(r"\d", v):
            raise ValueError(PASSWORD_RULES)
        return v


class ForgotPasswordIn(BaseModel):
    email: EmailStr


class ForgotPasswordOut(BaseModel):
    success: bool = True
    message: str
    demo_token: str | None = None   # demo mode: returned directly (no real emails)


class ResetPasswordIn(BaseModel):
    token: str = Field(min_length=10, max_length=64)
    new_password: str = Field(min_length=8, max_length=72, description=PASSWORD_RULES)

    @field_validator("new_password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not re.search(r"[A-Za-z]", v) or not re.search(r"\d", v):
            raise ValueError(PASSWORD_RULES)
        return v


TokenOut.model_rebuild()
