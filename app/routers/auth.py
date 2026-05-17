"""
app/routers/auth.py — POST /auth/register and POST /auth/login

Routers are intentionally thin: validate input → call service → return response.
All business logic lives in app/services/auth_service.py.
"""

from fastapi import APIRouter, status

from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.user import UserResponse
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
)
async def register(body: RegisterRequest) -> UserResponse:
    """
    Create a new user account.

    - **email**: must be unique across the system
    - **username**: 3–50 characters, must be unique
    - **password**: minimum 8 characters (stored as bcrypt hash)
    """
    return await auth_service.register_user(body)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Obtain a JWT access token",
)
async def login(body: LoginRequest) -> TokenResponse:
    """
    Authenticate with email + password.

    Returns a Bearer token. Include it in subsequent requests:
    `Authorization: Bearer <token>`
    """
    return await auth_service.login_user(body)
