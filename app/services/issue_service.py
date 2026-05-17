"""
app/services/issue_service.py — Business logic for Issues and Activity logs.

Key rules (from PDF):
  - Only project members/owner can view or modify issues.
  - Only the issue reporter OR project owner can delete an issue.
  - Return 403 (not 404) for permission failures.
  - Automatically log an IssueActivity row whenever status, priority,
    assignee, title, or description changes. Append-only, never mutated.
  - DELETE is a soft-delete (is_deleted=True), activity log is preserved.
"""

import uuid

from fastapi import HTTPException, status

from app.models.activity import IssueActivity
from app.models.issue import Issue
from app.models.user import User
from app.schemas.activity import ActivityResponse
from app.schemas.common import PaginatedResponse
from app.core.pagination import paginate
from app.schemas.issue import (
    CreateIssueRequest,
    IssueFilterParams,
    IssueResponse,
    UpdateIssueRequest,
)
from app.services.project_service import get_project_and_check_access

# Fields that trigger an IssueActivity row when changed (from PDF spec)
TRACKED_FIELDS: frozenset[str] = frozenset(
    {"title", "description", "status", "priority", "assignee_id"}
)


# ── Internal helpers ───────────────────────────────────────────────────────────

async def _get_issue_or_404(
    issue_id: uuid.UUID,
    project_id: uuid.UUID,
) -> Issue:
    """Return the issue or raise 404. Excludes soft-deleted issues."""
    issue = await Issue.get_or_none(
        id=issue_id, project_id=project_id, is_deleted=False
    )
    if not issue:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Issue not found",
        )
    return issue


async def _log_activity(
    issue: Issue,
    actor: User,
    field: str,
    old_value: object,
    new_value: object,
) -> None:
    """Insert one append-only audit row. Values are stored as strings."""
    await IssueActivity.create(
        issue=issue,
        actor=actor,
        field=field,
        old_value=str(old_value) if old_value is not None else None,
        new_value=str(new_value) if new_value is not None else None,
    )


# ── Service functions ──────────────────────────────────────────────────────────

async def create_issue(
    project_id: uuid.UUID,
    data: CreateIssueRequest,
    current_user: User,
) -> IssueResponse:
    """Create a new issue inside a project. Reporter = current user."""
    await get_project_and_check_access(project_id, current_user)

    # Validate assignee exists (if provided)
    if data.assignee_id:
        if not await User.exists(id=data.assignee_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Assignee user not found",
            )

    issue = await Issue.create(
        title=data.title,
        description=data.description,
        status=data.status,
        priority=data.priority,
        due_date=data.due_date,
        project_id=project_id,
        reporter=current_user,
        assignee_id=data.assignee_id,
    )
    return IssueResponse.model_validate(issue)


async def list_issues(
    project_id: uuid.UUID,
    filters: IssueFilterParams,
    current_user: User,
) -> PaginatedResponse[IssueResponse]:
    """
    List issues with filtering, sorting, and pagination.

    Filters : ?status, ?priority, ?assignee_id, ?due_before, ?due_after
    Sorting : ?sort_by=created_at|due_date|priority|status  &  ?order=asc|desc
    Pagination: ?page (default 1) & ?page_size (default 20, max 100)
    """
    await get_project_and_check_access(project_id, current_user)

    qs = Issue.filter(project_id=project_id, is_deleted=False)

    # ── Apply filters ──────────────────────────────────────────────
    if filters.status:
        qs = qs.filter(status=filters.status)
    if filters.priority:
        qs = qs.filter(priority=filters.priority)
    if filters.assignee_id:
        qs = qs.filter(assignee_id=filters.assignee_id)
    if filters.due_before:
        qs = qs.filter(due_date__lte=filters.due_before)
    if filters.due_after:
        qs = qs.filter(due_date__gte=filters.due_after)

    # ── Apply sorting ──────────────────────────────────────────────
    # Prefix "-" means DESC in Tortoise ORM's order_by()
    sort_prefix = "" if filters.order == "asc" else "-"
    qs = qs.order_by(f"{sort_prefix}{filters.sort_by}")

    # ── Pagination ─────────────────────────────────────────────────
    return await paginate(qs, IssueResponse.model_validate, filters.page, filters.page_size)


async def get_issue(
    project_id: uuid.UUID,
    issue_id: uuid.UUID,
    current_user: User,
) -> IssueResponse:
    await get_project_and_check_access(project_id, current_user)
    issue = await _get_issue_or_404(issue_id, project_id)
    return IssueResponse.model_validate(issue)


async def update_issue(
    project_id: uuid.UUID,
    issue_id: uuid.UUID,
    data: UpdateIssueRequest,
    current_user: User,
) -> IssueResponse:
    """
    Update issue fields and automatically log activity for every tracked
    field that actually changed.

    Uses model_fields_set to distinguish "field not sent" from "field sent
    as null", enabling precise activity tracking.
    """
    await get_project_and_check_access(project_id, current_user)
    issue = await _get_issue_or_404(issue_id, project_id)

    # Validate new assignee if provided
    if "assignee_id" in data.model_fields_set and data.assignee_id is not None:
        if not await User.exists(id=data.assignee_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Assignee user not found",
            )

    # Apply changes and log activity for tracked fields
    for field in data.model_fields_set:
        new_val = getattr(data, field)
        old_val = getattr(issue, field)

        # Log activity only when the value actually changed
        if field in TRACKED_FIELDS and str(old_val) != str(new_val):
            await _log_activity(issue, current_user, field, old_val, new_val)

        setattr(issue, field, new_val)

    await issue.save()
    await issue.refresh_from_db()
    return IssueResponse.model_validate(issue)


async def delete_issue(
    project_id: uuid.UUID,
    issue_id: uuid.UUID,
    current_user: User,
) -> None:
    """
    Soft-delete an issue (is_deleted=True).

    Only the issue reporter OR the project owner can delete.
    Returns 403 if neither condition is met (PDF requirement).
    """
    project = await get_project_and_check_access(project_id, current_user)
    issue = await _get_issue_or_404(issue_id, project_id)

    is_reporter = issue.reporter_id == current_user.id
    is_owner = project.owner_id == current_user.id

    if not is_reporter and not is_owner:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the issue reporter or project owner can delete this issue",
        )

    # Soft delete — preserves the row and the activity log
    issue.is_deleted = True
    await issue.save()


async def list_activity(
    project_id: uuid.UUID,
    issue_id: uuid.UUID,
    current_user: User,
    page: int,
    page_size: int,
) -> PaginatedResponse[ActivityResponse]:
    """Return the full, append-only activity log for one issue."""
    await get_project_and_check_access(project_id, current_user)
    await _get_issue_or_404(issue_id, project_id)

    qs = IssueActivity.filter(issue_id=issue_id).order_by("created_at")

    return await paginate(qs, ActivityResponse.model_validate, page, page_size)
