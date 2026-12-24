"""Pydantic schemas for learner registration and login."""

from pydantic import BaseModel, Field, field_validator


class RegisterRequest(BaseModel):
    """Request payload for registering a new learner."""

    full_name: str = Field(min_length=1, max_length=120)
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=6, max_length=128)

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("full_name must not be blank.")
        return stripped

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        normalized = value.strip().lower()
        if "@" not in normalized or "." not in normalized.split("@")[-1]:
            raise ValueError("email must be a valid email address.")
        return normalized


class LoginRequest(BaseModel):
    """Request payload for authenticating an existing learner."""

    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class AuthResponse(BaseModel):
    """Response payload returned after successful registration or login."""

    learner_id: int
    full_name: str
    email: str
    access_token: str
    token_type: str = "bearer"
