"""
app/schemas/activity.py

Response schemas for the activity / audit log endpoint.

Endpoint:
  GET /projects/{id}/issues/{iid}/activity
  → PaginatedResponse[ActivityResponse]

Design notes:
  - IssueActivity rows are NEVER mutated — so there is no request schema here.
    Activity records are created automatically by the service layer whenever
    a tracked field on an Issue changes. There is no "create activity" endpoint.

  - old_value / new_value are nullable because:
      * A field being set for the first time has no old_value (e.g. assignee: None → user)
      * A field being cleared has no new_value (e.g. assignee: user → None)
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ActivityResponse(BaseModel):
    """
    A single audit log entry for one field change on an Issue.

    Example (status changed from TODO → IN_PROGRESS by user X):
        {
            "id":         "...",
            "issue_id":   "...",
            "actor_id":   "...",
            "field":      "status",
            "old_value":  "TODO",
            "new_value":  "IN_PROGRESS",
            "created_at": "2024-01-15T10:30:00Z"
        }
    """

    id: uuid.UUID
    issue_id: uuid.UUID   # which issue was modified
    actor_id: uuid.UUID   # which user made the change
    field: str            # name of the changed field, e.g. "status", "assignee"
    old_value: str | None # value before the change (None if field was unset)
    new_value: str | None # value after the change  (None if field was cleared)
    created_at: datetime  # when the change happened — immutable, append-only

    # Needed to parse Tortoise IssueActivity objects directly
    model_config = ConfigDict(from_attributes=True)
