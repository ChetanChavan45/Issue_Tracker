"""
app/models/activity.py

IssueActivity model — append-only audit log.

Every time a tracked field on an Issue changes, a new IssueActivity
row is inserted. Rows are NEVER updated or deleted — this is an
immutable audit trail (the PDF explicitly requires this).

Tracked fields (from assessment):
  - status
  - priority
  - assignee
  - title
  - description

Relationships:
  - issue → Issue (FK)  — which issue was modified
  - actor → User  (FK)  — which user made the change
"""

import uuid

from tortoise import fields
from tortoise.models import Model


class IssueActivity(Model):
    """
    An immutable record of a single field change on an Issue.

    Example row:
      issue_id  = <uuid of the issue>
      actor_id  = <uuid of the user who made the change>
      field     = "status"
      old_value = "TODO"
      new_value = "IN_PROGRESS"
      created_at = 2024-01-15T10:30:00Z

    Design notes:
      - No updated_at — rows are never mutated after INSERT.
      - old_value / new_value are stored as plain strings (the PDF
        says "string representation"), keeping the schema generic
        and avoiding type-specific columns.
      - null=True on old_value handles the first assignment case
        (e.g. when an assignee is set for the first time: old=None).
    """

    # ── Primary Key ───────────────────────────────────────────────────
    id: uuid.UUID = fields.UUIDField(pk=True, default=uuid.uuid4)

    # ── Relationships ─────────────────────────────────────────────────
    # FK → Issue: CASCADE — if the issue is hard-deleted, lose the log.
    # (In practice, our soft-delete keeps issues alive, so this is safe.)
    issue: fields.ForeignKeyRelation["Issue"] = fields.ForeignKeyField(   # type: ignore[name-defined]  # noqa: F821
        model_name="models.Issue",
        related_name="activities",
        on_delete=fields.CASCADE,
    )

    # FK → User: RESTRICT — don't delete users who have audit history.
    # Preserving audit trails is critical for accountability.
    actor: fields.ForeignKeyRelation["User"] = fields.ForeignKeyField(   # type: ignore[name-defined]  # noqa: F821
        model_name="models.User",
        related_name="activities",
        on_delete=fields.RESTRICT,
    )

    # ── Audit Fields ──────────────────────────────────────────────────
    # The name of the field that changed, e.g. "status", "assignee"
    field: str = fields.CharField(max_length=100)

    # String representation of the value before the change.
    # null=True handles the case where the field had no previous value
    # (e.g. assignee was None before first assignment).
    old_value: str | None = fields.TextField(null=True)

    # String representation of the value after the change.
    new_value: str | None = fields.TextField(null=True)

    # ── Timestamp ─────────────────────────────────────────────────────
    # Only created_at — this row is never updated.
    # index=True: activity log is almost always queried in chronological order.
    created_at = fields.DatetimeField(auto_now_add=True, index=True)

    class Meta:
        table = "issue_activities"
        # Composite index: fetching all activity for a specific issue is the
        # most common query pattern (GET /projects/{id}/issues/{iid}/activity).
        # PostgreSQL can scan this index very efficiently.
        indexes = [("issue_id", "created_at")]

    def __str__(self) -> str:
        return (
            f"<IssueActivity issue={self.issue_id} "
            f"field={self.field!r} actor={self.actor_id}>"
        )
