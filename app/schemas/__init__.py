"""
app/schemas/__init__.py

Central export point for all Pydantic schemas.

Importing from here keeps other modules clean:
    from app.schemas import UserResponse, IssueResponse, TokenResponse
    from app.schemas import PaginatedResponse

Grouped by domain for readability.
"""

# Common / shared
from app.schemas.common import PaginatedResponse

# Auth
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse

# Users
from app.schemas.user import UserResponse

# Projects
from app.schemas.project import (
    AddMemberRequest,
    CreateProjectRequest,
    MemberResponse,
    ProjectResponse,
    UpdateProjectRequest,
)

# Issues
from app.schemas.issue import (
    CreateIssueRequest,
    IssueFilterParams,
    IssueResponse,
    UpdateIssueRequest,
)

# Activity
from app.schemas.activity import ActivityResponse

__all__ = [
    # Common
    "PaginatedResponse",
    # Auth
    "RegisterRequest",
    "LoginRequest",
    "TokenResponse",
    # Users
    "UserResponse",
    # Projects
    "CreateProjectRequest",
    "UpdateProjectRequest",
    "AddMemberRequest",
    "ProjectResponse",
    "MemberResponse",
    # Issues
    "CreateIssueRequest",
    "UpdateIssueRequest",
    "IssueFilterParams",
    "IssueResponse",
    # Activity
    "ActivityResponse",
]
