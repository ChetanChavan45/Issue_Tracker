"""
app/services/auth_service.py — Business logic for registration and login.

Routers call these functions; they never touch the DB directly.
"""

from fastapi import HTTPException, status

from app.core.auth import create_access_token
from app.core.security import hash_password, verify_password
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.user import UserResponse


async def register_user(data: RegisterRequest) -> UserResponse:
    """
    Create a new user account.

    Raises 400 if the email or username is already taken.
    Returns the public UserResponse (no password_hash).
    """
    if await User.exists(email=data.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email already exists",
        )

    if await User.exists(username=data.username):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This username is already taken",
        )

    user = await User.create(
        email=data.email,
        username=data.username,
        password_hash=hash_password(data.password),
    )
    return UserResponse.model_validate(user)


async def login_user(data: LoginRequest) -> TokenResponse:
    """
    Validate credentials and return a JWT access token.

    We intentionally use the same error message for "user not found"
    and "wrong password" — prevents email enumeration attacks.
    """
    user = await User.get_or_none(email=data.email)

    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    token = create_access_token(str(user.id))
    return TokenResponse(access_token=token)
