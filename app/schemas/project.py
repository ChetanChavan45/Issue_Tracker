"""
app/schemas/project.py

Request and response schemas for /projects endpoints.

Endpoints covered:
  POST   /projects                       → CreateProjectRequest  → ProjectResponse
  GET    /projects                       → (no request body)     → PaginatedResponse[ProjectResponse]
  GET    /projects/{id}                  → (no request body)     → ProjectResponse
  POST   /projects/{id}/members         → AddMemberRequest      → MemberResponse
  DELETE /projects/{id}/members/{uid}   → (no request body)     → (204 No Content)

Why separate Create and Update schemas?
  - CreateProjectRequest: 'name' is REQUIRED (the project must have a name).
  - UpdateProjectRequest: all fields are OPTIONAL (PATCH semantics — only
    send what you want to change). Making them all Optional[...] = None
    means "if you don't include this field, don't change it".

  Sharing one schema would either force name on updates or make it
  optional on creates — both wrong. Separation keeps contracts clear.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


# ── Request Schemas ────────────────────────────────────────────────────────────


class CreateProjectRequest(BaseModel):
    """Body for POST /projects."""

    name: str = Field(
        min_length=1,
        max_length=255,
        description="Human-readable project name",
    )
    description: str | None = Field(
        default=None,
        description="Optional longer description of the project's purpose",
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "Backend Refactor",
                "description": "Refactoring the legacy API to FastAPI",
            }
        }
    )


class UpdateProjectRequest(BaseModel):
    """
    Body for PATCH /projects/{id}.

    All fields are optional — only the provided fields will be updated.
    The service layer uses model_fields_set to know which fields the
    client actually sent vs which are just default None values.
    """

    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None


class AddMemberRequest(BaseModel):
    """Body for POST /projects/{id}/members."""

    user_id: uuid.UUID = Field(description="UUID of the user to add as a member")


# ── Response Schemas ───────────────────────────────────────────────────────────


class ProjectResponse(BaseModel):
    """
    Returned for GET /projects and GET /projects/{id}.

    owner_id is a UUID instead of a nested UserResponse to keep the
    response lightweight. If callers need full owner details, they
    can call GET /users/me or we can add an embed param later.

    Tortoise stores FK references as `<field>_id` attributes on the model,
    so project.owner_id gives us the UUID without triggering a DB query.
    """

    id: uuid.UUID
    name: str
    description: str | None
    owner_id: uuid.UUID        # project.owner_id — no extra DB query needed
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MemberResponse(BaseModel):
    """
    Returned after POST /projects/{id}/members.
    Confirms which user was added and to which project.
    """

    project_id: uuid.UUID
    user_id: uuid.UUID
    message: str = "Member added successfully"
