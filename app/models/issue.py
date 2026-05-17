"""
app/models/issue.py

Issue model — the core work item in the tracker.

Enums:
  IssueStatus   — lifecycle state: TODO → IN_PROGRESS → DONE
  IssuePriority — urgency level: LOW | MEDIUM | HIGH | CRITICAL

Relationships:
  - project  → Project (FK)  — which project this issue belongs to
  - reporter → User   (FK)   — who created the issue
  - assignee → User   (FK, nullable) — who is responsible for fixing it

Indexes:
  - status    → frequently filtered in list queries (?status=TODO)
  - priority  → frequently filtered (?priority=HIGH)
  - due_date  → used for ?due_before / ?due_after filter + sorting
  - created_at→ default sort column
  - project_id is automatically indexed as a FK column by PostgreSQL
"""

import uuid
from enum import Enum

from tortoise import fields
from tortoise.models import Model


# ── Enums ─────────────────────────────────────────────────────────────────────
# Inheriting from (str, Enum) means the values are plain strings in JSON,
# which makes serialisation with Pydantic v2 seamless.

class IssueStatus(str, Enum):
    """Lifecycle state of an issue."""
    TODO        = "TODO"
    IN_PROGRESS = "IN_PROGRESS"
    DONE        = "DONE"


class IssuePriority(str, Enum):
    """Urgency level of an issue."""
    LOW      = "LOW"
    MEDIUM   = "MEDIUM"
    HIGH     = "HIGH"
    CRITICAL = "CRITICAL"


# ── Model ─────────────────────────────────────────────────────────────────────

class Issue(Model):
    """
    Represents a single task / bug / feature request inside a project.

    Status and Priority are stored as VARCHAR in PostgreSQL (via CharEnumField).
    The Python enum is enforced at the ORM layer, not via a PG ENUM type —
    this makes migrations simpler when adding new enum values.

    Soft Delete (Bonus):
      is_deleted=True means the issue is 'archived' instead of physically removed.
      All list queries in the service layer filter is_deleted=False by default.
    """

    # ── Primary Key ───────────────────────────────────────────────────
    id: uuid.UUID = fields.UUIDField(pk=True, default=uuid.uuid4)

    # ── Core Fields ───────────────────────────────────────────────────
    title: str = fields.CharField(max_length=500)
    description: str | None = fields.TextField(null=True)

    # CharEnumField stores the enum VALUE (e.g. "TODO") as a VARCHAR.
    # index=True is essential — the most common filter in any issue tracker.
    status: IssueStatus = fields.CharEnumField(
        enum_type=IssueStatus,
        default=IssueStatus.TODO,
        max_length=20,
        index=True,            # WHY: ?status= filter runs on every list request
    )

    priority: IssuePriority = fields.CharEnumField(
        enum_type=IssuePriority,
        default=IssuePriority.MEDIUM,
        max_length=10,
        index=True,            # WHY: ?priority= filter runs on every list request
    )

    # DateField (date only, no time) — nullable because due date is optional.
    # index=True supports ?due_before / ?due_after filters and ?sort_by=due_date.
    due_date = fields.DateField(null=True, index=True)

    # ── Soft Delete (Bonus Feature) ───────────────────────────────────
    # DELETE endpoint marks this True instead of physically removing the row.
    # The activity log is preserved. Append-only audit trail stays intact.
    is_deleted: bool = fields.BooleanField(default=False)

    # ── Relationships ─────────────────────────────────────────────────
    # FK → Project: every issue belongs to exactly one project.
    # CASCADE: if the project is deleted, all its issues are also deleted.
    project: fields.ForeignKeyRelation["Project"] = fields.ForeignKeyField(   # type: ignore[name-defined]  # noqa: F821
        model_name="models.Project",
        related_name="issues",
        on_delete=fields.CASCADE,
    )

    # FK → User (reporter): who filed this issue. Cannot be null.
    # RESTRICT: we don't want to delete a user who has reported issues.
    reporter: fields.ForeignKeyRelation["User"] = fields.ForeignKeyField(   # type: ignore[name-defined]  # noqa: F821
        model_name="models.User",
        related_name="reported_issues",
        on_delete=fields.RESTRICT,
    )

    # FK → User (assignee): optional — issue may be unassigned.
    # SET_NULL: if the assigned user is deleted, we clear the assignment
    # instead of deleting the issue.
    assignee: fields.ForeignKeyRelation["User"] | None = fields.ForeignKeyField(   # type: ignore[name-defined]  # noqa: F821
        model_name="models.User",
        related_name="assigned_issues",
        null=True,
        on_delete=fields.SET_NULL,
    )

    # ── Timestamps ────────────────────────────────────────────────────
    # created_at is indexed because ?sort_by=created_at is the default sort.
    created_at = fields.DatetimeField(auto_now_add=True, index=True)
    updated_at = fields.DatetimeField(auto_now=True)

    # ── Reverse Relations ─────────────────────────────────────────────
    activities: fields.ReverseRelation["IssueActivity"]   # type: ignore[name-defined]  # noqa: F821

    class Meta:
        table = "issues"

    def __str__(self) -> str:
        return f"<Issue id={self.id} title={self.title!r} status={self.status}>"
