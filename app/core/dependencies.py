"""
app/core/dependencies.py — Reusable FastAPI Depends() helpers.

get_current_user:
    Extracts and validates the Bearer JWT on every protected route.
    Usage: current_user: User = Depends(get_current_user)
"""

import uuid

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.auth import decode_access_token
from app.models.user import User

# HTTPBearer reads the "Authorization: Bearer <token>" header automatically.
# auto_error=True means FastAPI returns 403 immediately if the header is missing.
bearer_scheme = HTTPBearer(auto_error=True)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> User:
    """
    Dependency injected into every protected route.

    Flow:
      1. HTTPBearer extracts the token from the Authorization header.
      2. decode_access_token verifies the JWT signature and expiry.
      3. We load the User from the DB using the sub (user UUID) claim.
      4. Any failure raises HTTP 401.
    """
    token = credentials.credentials
    user_id_str = decode_access_token(token)

    if not user_id_str:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        user_id = uuid.UUID(user_id_str)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed token subject",
        )

    user = await User.get_or_none(id=user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found",
        )

    return user
