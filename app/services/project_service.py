"""
app/services/project_service.py — Business logic for projects and membership.

Key authorization rules (from PDF):
  - Only owner OR members can view a project's data.
  - Only the owner can add / remove members.
  - Return 403 (not 404) when user lacks permission.
"""

import uuid

from fastapi import HTTPException, status
from tortoise.expressions import Q

from app.models.project import Project
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.core.pagination import paginate
from app.schemas.project import (
    CreateProjectRequest,
    ProjectResponse,
    UpdateProjectRequest,
)


# ── Internal helper ────────────────────────────────────────────────────────────

async def get_project_and_check_access(
    project_id: uuid.UUID,
    current_user: User,
) -> Project:
    """
    Fetch a project and verify the caller is the owner or a member.

    Returns 404 if the project doesn't exist.
    Returns 403 if the project exists but the user has no access.
    (PDF requirement: return 403, not 404, for permission failures.)
    """
    project = await Project.get_or_none(id=project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )

    # Owner always has full access — compare stored FK UUID directly
    if project.owner_id == current_user.id:
        return project

    # Check membership via the M2M join table
    is_member = await project.members.filter(id=current_user.id).exists()
    if not is_member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this project",
        )

    return project


async def _require_owner(project: Project, current_user: User) -> None:
    """Raise 403 if the current user is not the project owner."""
    if project.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the project owner can perform this action",
        )


# ── Service functions ──────────────────────────────────────────────────────────

async def create_project(
    data: CreateProjectRequest,
    owner: User,
) -> ProjectResponse:
    project = await Project.create(
        name=data.name,
        description=data.description,
        owner=owner,
    )
    return ProjectResponse.model_validate(project)


async def list_projects(
    current_user: User,
    page: int,
    page_size: int,
) -> PaginatedResponse[ProjectResponse]:
    """Return all projects where the user is owner OR member (distinct)."""
    qs = (
        Project.filter(Q(owner=current_user) | Q(members=current_user))
        .distinct()
        .order_by("-created_at")
    )

    return await paginate(qs, ProjectResponse.model_validate, page, page_size)


async def get_project(
    project_id: uuid.UUID,
    current_user: User,
) -> ProjectResponse:
    project = await get_project_and_check_access(project_id, current_user)
    return ProjectResponse.model_validate(project)


async def update_project(
    project_id: uuid.UUID,
    data: UpdateProjectRequest,
    current_user: User,
) -> ProjectResponse:
    project = await get_project_and_check_access(project_id, current_user)
    await _require_owner(project, current_user)

    # Only update fields that were actually sent (PATCH semantics)
    for field in data.model_fields_set:
        setattr(project, field, getattr(data, field))
    await project.save()

    return ProjectResponse.model_validate(project)


async def add_member(
    project_id: uuid.UUID,
    user_id: uuid.UUID,
    current_user: User,
) -> dict:
    project = await Project.get_or_none(id=project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    await _require_owner(project, current_user)

    target_user = await User.get_or_none(id=user_id)
    if not target_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    # Prevent adding the owner as a member (redundant)
    if user_id == project.owner_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The project owner is already an implicit member",
        )

    already_member = await project.members.filter(id=user_id).exists()
    if already_member:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User is already a member of this project",
        )

    await project.members.add(target_user)
    return {"project_id": project_id, "user_id": user_id, "message": "Member added successfully"}


async def remove_member(
    project_id: uuid.UUID,
    user_id: uuid.UUID,
    current_user: User,
) -> None:
    project = await Project.get_or_none(id=project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    await _require_owner(project, current_user)

    target_user = await User.get_or_none(id=user_id)
    if not target_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    is_member = await project.members.filter(id=user_id).exists()
    if not is_member:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User is not a member of this project",
        )

    await project.members.remove(target_user)
