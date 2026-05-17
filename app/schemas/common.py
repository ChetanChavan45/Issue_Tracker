"""
app/schemas/common.py

Shared building blocks used across all schema modules.

Contains:
  - PaginatedResponse[T]  — the generic response envelope required by the PDF.
  - All list endpoints must return this exact shape:
        {
            "data":      [...],
            "total":     N,
            "page":      N,
            "page_size": N
        }

Why a Generic schema?
  PaginatedResponse[IssueResponse] and PaginatedResponse[ProjectResponse]
  are separate concrete types. Pydantic generates the correct OpenAPI schema
  for each, giving /docs accurate type information without code duplication.
"""

from typing import Generic, TypeVar

from pydantic import BaseModel, Field

# T represents the type of items inside "data" (e.g. IssueResponse, ProjectResponse)
T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    """
    Standard paginated response envelope.

    Every list endpoint returns this structure — enforced uniformly
    across the codebase so API consumers always know what to expect.

    Example:
        GET /projects/123/issues?page=2&page_size=10
        →  { "data": [...10 issues...], "total": 47, "page": 2, "page_size": 10 }
    """

    data: list[T]

    # Total number of records matching the current filters (not just this page).
    # Clients need this to calculate total pages: ceil(total / page_size).
    total: int = Field(ge=0)

    # Current page number (1-indexed, as required by the PDF).
    page: int = Field(ge=1)

    # Number of items per page. Default 20, max 100 (enforced in service layer).
    page_size: int = Field(ge=1, le=100)
