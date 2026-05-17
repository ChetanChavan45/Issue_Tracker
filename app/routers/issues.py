"""
app/routers/issues.py — Issue CRUD and Activity log.

Routes:
  POST   /projects/{project_id}/issues                        Create issue
  GET    /projects/{project_id}/issues                        List issues (filtered/sorted/paginated)
  GET    /projects/{project_id}/issues/{issue_id}             Get issue detail
  PATCH  /projects/{project_id}/issues/{issue_id}             Update issue
  DELETE /projects/{project_id}/issues/{issue_id}             Soft-delete issue
  GET    /projects/{project_id}/issues/{issue_id}/activity    List issue activity
"""

import uuid

from fastapi import APIRouter, Depends, Query, status

from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.activity import ActivityResponse
from app.schemas.common import PaginatedResponse
from app.schemas.issue import (
    CreateIssueRequest,
    IssueFilterParams,
    IssueResponse,
    UpdateIssueRequest,
)
from app.services import issue_service

router = APIRouter(prefix="/projects/{project_id}/issues", tags=["Issues"])


@router.post(
    "",
    response_model=IssueResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new issue",
)
async def create_issue(
    project_id: uuid.UUID,
    body: CreateIssueRequest,
    current_user: User = Depends(get_current_user),
) -> IssueResponse:
    """
    Create a new issue inside a project.
    Only accessible to project owner or members.
    The current user automatically becomes the reporter.
    """
    return await issue_service.create_issue(project_id, body, current_user)


@router.get(
    "",
    response_model=PaginatedResponse[IssueResponse],
    summary="List issues with filters and sorting",
)
async def list_issues(
    project_id: uuid.UUID,
    filters: IssueFilterParams = Depends(),
    current_user: User = Depends(get_current_user),
) -> PaginatedResponse[IssueResponse]:
    """
    List issues for a specific project.
    Supports pagination, filtering by status/priority/assignee/dates,
    and sorting by various fields.
    """
    return await issue_service.list_issues(project_id, filters, current_user)


@router.get(
    "/{issue_id}",
    response_model=IssueResponse,
    summary="Get issue detail",
)
async def get_issue(
    project_id: uuid.UUID,
    issue_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
) -> IssueResponse:
    """Get the details of a specific issue."""
    return await issue_service.get_issue(project_id, issue_id, current_user)


@router.patch(
    "/{issue_id}",
    response_model=IssueResponse,
    summary="Update an issue",
)
async def update_issue(
    project_id: uuid.UUID,
    issue_id: uuid.UUID,
    body: UpdateIssueRequest,
    current_user: User = Depends(get_current_user),
) -> IssueResponse:
    """
    Partially update an issue (PATCH semantics).
    Any changes to tracked fields (status, priority, assignee_id, title, description)
    will automatically generate an IssueActivity log entry.
    """
    return await issue_service.update_issue(project_id, issue_id, body, current_user)


@router.delete(
    "/{issue_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Soft-delete an issue",
)
async def delete_issue(
    project_id: uuid.UUID,
    issue_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
) -> None:
    """
    Soft-delete an issue.
    Only the **issue reporter** or the **project owner** can delete the issue.
    """
    await issue_service.delete_issue(project_id, issue_id, current_user)


@router.get(
    "/{issue_id}/activity",
    response_model=PaginatedResponse[ActivityResponse],
    summary="List activity log for an issue",
)
async def list_activity(
    project_id: uuid.UUID,
    issue_id: uuid.UUID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
) -> PaginatedResponse[ActivityResponse]:
    """
    Returns the full, append-only activity log (audit trail) for an issue,
    sorted from oldest to newest.
    """
    return await issue_service.list_activity(project_id, issue_id, current_user, page, page_size)
