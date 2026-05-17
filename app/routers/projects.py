"""
app/routers/projects.py — Project CRUD and membership management.

Routes:
  POST   /projects                        Create a project
  GET    /projects                        List accessible projects
  GET    /projects/{project_id}           Get project detail
  POST   /projects/{project_id}/members  Add a member
  DELETE /projects/{project_id}/members/{user_id}  Remove a member
"""

import uuid

from fastapi import APIRouter, Depends, Query, status

from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.project import (
    AddMemberRequest,
    CreateProjectRequest,
    ProjectResponse,
    UpdateProjectRequest,
)
from app.services import project_service

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.post(
    "",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new project",
)
async def create_project(
    body: CreateProjectRequest,
    current_user: User = Depends(get_current_user),
) -> ProjectResponse:
    """
    Create a project. The authenticated user becomes the **owner**.
    """
    return await project_service.create_project(body, current_user)


@router.get(
    "",
    response_model=PaginatedResponse[ProjectResponse],
    summary="List projects (owner or member)",
)
async def list_projects(
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(get_current_user),
) -> PaginatedResponse[ProjectResponse]:
    """
    Returns all projects where the authenticated user is the owner or a member.
    """
    return await project_service.list_projects(current_user, page, page_size)


@router.get(
    "/{project_id}",
    response_model=ProjectResponse,
    summary="Get project detail",
)
async def get_project(
    project_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
) -> ProjectResponse:
    """
    Returns the project detail. Only accessible to project owner or members.
    Returns **403** if you are not a member.
    """
    return await project_service.get_project(project_id, current_user)


@router.patch(
    "/{project_id}",
    response_model=ProjectResponse,
    summary="Update a project",
)
async def update_project(
    project_id: uuid.UUID,
    body: UpdateProjectRequest,
    current_user: User = Depends(get_current_user),
) -> ProjectResponse:
    """
    Partially update a project's name or description (PATCH semantics).
    Only the **project owner** can update it.
    """
    return await project_service.update_project(project_id, body, current_user)


@router.post(
    "/{project_id}/members",
    status_code=status.HTTP_201_CREATED,
    summary="Add a member to a project",
)
async def add_member(
    project_id: uuid.UUID,
    body: AddMemberRequest,
    current_user: User = Depends(get_current_user),
) -> dict:
    """
    Add a user as a member of the project.
    Only the **project owner** can add members.
    """
    return await project_service.add_member(project_id, body.user_id, current_user)


@router.delete(
    "/{project_id}/members/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove a member from a project",
)
async def remove_member(
    project_id: uuid.UUID,
    user_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
) -> None:
    """
    Remove a user from the project's member list.
    Only the **project owner** can remove members.
    """
    await project_service.remove_member(project_id, user_id, current_user)
