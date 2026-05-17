"""
app/schemas/issue.py

Request and response schemas for /projects/{id}/issues endpoints.

Endpoints covered:
  POST   /projects/{id}/issues          → CreateIssueRequest   → IssueResponse
  GET    /projects/{id}/issues          → IssueFilterParams    → PaginatedResponse[IssueResponse]
  GET    /projects/{id}/issues/{iid}    → (no body)            → IssueResponse
  PATCH  /projects/{id}/issues/{iid}    → UpdateIssueRequest   → IssueResponse
  DELETE /projects/{id}/issues/{iid}    → (no body)            → (204 No Content)

Key design notes:
  - Enums are imported from app.models to keep a single source of truth.
    Pydantic v2 handles str enums natively — no extra config needed.
  - UpdateIssueRequest uses model_fields_set in the service layer to detect
    which fields were actually sent, enabling fine-grained activity logging.
  - IssueFilterParams is used as a FastAPI Depends() query-param schema —
    not a request body. FastAPI reads each field as a separate ?key=value param.
"""

import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

# Import enums from the model layer — single source of truth.
# Schemas reference enums; they don't redefine them.
from app.models.issue import IssuePriority, IssueStatus


# ── Request Schemas ────────────────────────────────────────────────────────────


class CreateIssueRequest(BaseModel):
    """Body for POST /projects/{id}/issues."""

    title: str = Field(min_length=1, max_length=500)
    description: str | None = None

    # Enums give the client a closed vocabulary and produce a clean
    # OpenAPI dropdown in /docs (no free-text mistakes possible).
    status: IssueStatus = Field(
        default=IssueStatus.TODO,
        description="Initial lifecycle state",
    )
    priority: IssuePriority = Field(
        default=IssuePriority.MEDIUM,
        description="Urgency level of the issue",
    )
    due_date: date | None = Field(
        default=None,
        description="Optional deadline (YYYY-MM-DD)",
    )
    assignee_id: uuid.UUID | None = Field(
        default=None,
        description="UUID of the user to assign this issue to",
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "Migrate database schema",
                "description": "Move from SQLAlchemy to Tortoise ORM",
                "status": "TODO",
                "priority": "HIGH"
            }
        }
    )


class UpdateIssueRequest(BaseModel):
    """
    Body for PATCH /projects/{id}/issues/{iid}.

    All fields optional — PATCH semantics (update only what's sent).

    HOW ACTIVITY LOGGING WORKS WITH THIS SCHEMA:
    In the service layer, we call request.model_fields_set to get the
    set of field names the client actually included in the JSON body.

    Example:
        PATCH body: {"status": "IN_PROGRESS"}
        request.model_fields_set → {"status"}
        → Only log an activity row for "status"
        → Don't touch title, priority, etc.

    This prevents false activity entries for fields the client didn't change.
    """

    title: str | None = Field(default=None, min_length=1, max_length=500)
    description: str | None = None
    status: IssueStatus | None = None
    priority: IssuePriority | None = None
    due_date: date | None = None
    assignee_id: uuid.UUID | None = None


# ── Query Parameter Schema ─────────────────────────────────────────────────────


class IssueFilterParams(BaseModel):
    """
    Query parameters for GET /projects/{id}/issues.

    Used with FastAPI's Depends():
        async def list_issues(filters: IssueFilterParams = Depends()):
            ...

    FastAPI reads each field from the URL query string, e.g.:
        GET /projects/123/issues?status=TODO&priority=HIGH&page=2

    All fields are Optional — no filter means "return all".
    Pagination fields have default values matching the PDF requirements:
        default page_size = 20, max page_size = 100.
    """

    # ── Filters ───────────────────────────────────────────────────────
    status: IssueStatus | None = None
    priority: IssuePriority | None = None
    assignee_id: uuid.UUID | None = None
    due_before: date | None = Field(
        default=None,
        description="Return issues with due_date <= this date",
    )
    due_after: date | None = Field(
        default=None,
        description="Return issues with due_date >= this date",
    )

    # ── Sorting ───────────────────────────────────────────────────────
    sort_by: str = Field(
        default="created_at",
        description="Field to sort by",
        pattern="^(created_at|due_date|priority|status)$",
    )
    order: str = Field(
        default="desc",
        description="Sort direction",
        pattern="^(asc|desc)$",
    )

    # ── Pagination ────────────────────────────────────────────────────
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


# ── Response Schemas ───────────────────────────────────────────────────────────


class IssueResponse(BaseModel):
    """
    Returned for all issue read operations.

    Uses `*_id` suffix for FK references (project_id, reporter_id, assignee_id)
    to avoid triggering extra DB queries. Tortoise stores these as attributes
    directly on the model instance when fetched normally.

    is_deleted is included so clients can visually mark archived issues
    (soft-delete bonus feature).
    """

    id: uuid.UUID
    title: str
    description: str | None
    status: IssueStatus
    priority: IssuePriority
    due_date: date | None

    # FK id fields — Tortoise sets these without a JOIN
    project_id: uuid.UUID
    reporter_id: uuid.UUID
    assignee_id: uuid.UUID | None

    # Soft delete flag (bonus feature)
    is_deleted: bool

    created_at: datetime
    updated_at: datetime

    # Required for Tortoise ORM → Pydantic conversion
    model_config = ConfigDict(from_attributes=True)
