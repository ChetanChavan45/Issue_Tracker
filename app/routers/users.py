"""
app/routers/users.py — GET /users/me

Returns the currently authenticated user's profile.
"""

from fastapi import APIRouter, Depends

from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.user import UserResponse

router = APIRouter(prefix="/users", tags=["Users"])


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current user profile",
)
async def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    """
    Returns the profile of the currently authenticated user.

    Requires: `Authorization: Bearer <token>`
    """
    return UserResponse.model_validate(current_user)
