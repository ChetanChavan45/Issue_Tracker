"""
app/schemas/auth.py

Request and response schemas for the /auth endpoints.

Endpoints:
  POST /auth/register  →  RegisterRequest  →  UserResponse
  POST /auth/login     →  LoginRequest     →  TokenResponse

Design principle — Request/Response separation:
  - Request schemas (RegisterRequest, LoginRequest) validate incoming data.
    They contain fields the CLIENT sends. Never include auto-generated fields
    like `id` or `created_at` — the server sets those.

  - Response schemas (TokenResponse) define what the SERVER returns.
    They never include sensitive data like password_hash.

  This strict separation prevents accidental data leaks and makes
  each schema's purpose immediately obvious to a code reviewer.
"""

from pydantic import BaseModel, EmailStr, Field


# ── Request Schemas ────────────────────────────────────────────────────────────


class RegisterRequest(BaseModel):
    """
    Data required to create a new account.

    Validation rules:
      - email      : must be a valid email address (pydantic EmailStr)
      - username   : 3–50 characters, alphanumeric + underscores preferred
      - password   : minimum 8 characters (hashed in security.py, never stored raw)
    """

    email: EmailStr
    username: str = Field(
        min_length=3,
        max_length=50,
        description="Unique display name for the user",
    )
    password: str = Field(
        min_length=8,
        max_length=128,
        description="Plain-text password — will be bcrypt-hashed before storage",
    )


class LoginRequest(BaseModel):
    """
    Credentials used to obtain a JWT access token.
    """

    email: EmailStr
    password: str = Field(min_length=1)


# ── Response Schemas ───────────────────────────────────────────────────────────


class TokenResponse(BaseModel):
    """
    Returned after a successful login.

    The client stores access_token and sends it as:
        Authorization: Bearer <access_token>
    on every subsequent request.

    token_type is always "bearer" — included so clients can be generic.
    """

    access_token: str
    token_type: str = "bearer"
