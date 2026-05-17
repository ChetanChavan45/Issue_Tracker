"""
app/models/user.py

The User model — the central identity entity.

Relationships (defined on OTHER models, visible here as reverse relations):
  - owned_projects   → Project.owner          (one User owns many Projects)
  - member_projects  → Project.members        (M2M, via ProjectMember join table)
  - reported_issues  → Issue.reporter         (one User reports many Issues)
  - assigned_issues  → Issue.assignee         (one User is assigned many Issues)
  - activities       → IssueActivity.actor    (one User performs many audit actions)
"""

import uuid

from tortoise import fields
from tortoise.models import Model


class User(Model):
    """
    Represents a registered user of the system.

    Password is never stored in plain text — only the bcrypt hash
    is persisted. The hashing itself is handled in app/core/security.py.
    """

    # ── Primary Key ───────────────────────────────────────────────────
    # UUID prevents sequential enumeration attacks and works well in
    # distributed systems. generated=False means we control the value.
    id: uuid.UUID = fields.UUIDField(pk=True, default=uuid.uuid4)

    # ── Identity Fields ───────────────────────────────────────────────
    # unique=True creates a UNIQUE constraint in PostgreSQL.
    # index=True adds a B-tree index — speeds up login lookups by email.
    email: str = fields.CharField(max_length=255, unique=True, index=True)

    # username is unique but we don't query it as often as email,
    # so we skip a separate index (the UNIQUE constraint is already an index).
    username: str = fields.CharField(max_length=100, unique=True)

    # Stores the bcrypt hash — never the raw password.
    password_hash: str = fields.CharField(max_length=255)

    # ── Timestamps ────────────────────────────────────────────────────
    # auto_now_add=True → set once at INSERT, never updated again.
    # auto_now=True      → updated automatically on every UPDATE.
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    # ── Reverse Relations (type hints only, Tortoise fills them at runtime) ──
    # These are declared for IDE support and documentation clarity.
    # They are not real database columns.
    owned_projects: fields.ReverseRelation["Project"]       # type: ignore[name-defined]  # noqa: F821
    member_projects: fields.ManyToManyRelation["Project"]   # type: ignore[name-defined]  # noqa: F821
    reported_issues: fields.ReverseRelation["Issue"]        # type: ignore[name-defined]  # noqa: F821
    assigned_issues: fields.ReverseRelation["Issue"]        # type: ignore[name-defined]  # noqa: F821
    activities: fields.ReverseRelation["IssueActivity"]     # type: ignore[name-defined]  # noqa: F821

    class Meta:
        table = "users"   # explicit table name — clean and predictable

    def __str__(self) -> str:
        return f"<User id={self.id} username={self.username}>"
