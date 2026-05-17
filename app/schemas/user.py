"""
app/schemas/user.py

Schemas for /users endpoints.

Endpoint:
  GET /users/me  →  UserResponse

Why from_attributes=True?
  Tortoise ORM returns model instances (e.g. a User object), NOT dicts.
  By default, Pydantic v2 only knows how to build a model from a dict.
  Setting from_attributes=True tells Pydantic: "also accept objects —
  read their attributes using getattr()."

  Without it:
      UserResponse(**user.__dict__)   # fragile, misses lazy-loaded FK ids
  With it:
      UserResponse.model_validate(user)  # clean, reliable, ORM-aware

  This is the correct Pydantic v2 equivalent of the old orm_mode=True.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr


class UserResponse(BaseModel):
    """
    Public representation of a User.

    Intentionally excludes:
      - password_hash  (never expose this — security risk)
      - updated_at     (internal implementation detail)

    This is what GET /users/me returns, and what is embedded in
    project/issue responses wherever a user reference is shown.
    """

    id: uuid.UUID
    email: EmailStr
    username: str
    created_at: datetime

    # from_attributes=True: allows UserResponse.model_validate(tortoise_user_obj)
    # Pydantic will use getattr(user, "id"), getattr(user, "email"), etc.
    model_config = ConfigDict(from_attributes=True)
