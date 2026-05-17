"""
app/models/project.py

Project model — a container for Issues, owned by one User,
with an optional set of member Users.

Relationships:
  - owner   → User (FK)       — exactly one User owns the project.
  - members → User (M2M)      — many Users can be members of many Projects.
                                 Tortoise auto-creates the "project_member"
                                 join table — no manual join model needed.

Reverse relations exposed on User:
  - user.owned_projects   → all projects the user owns
  - user.member_projects  → all projects the user is a member of
"""

import uuid

from tortoise import fields
from tortoise.models import Model


class Project(Model):
    """
    A project groups related issues together.

    One user is the designated owner (FK). Additionally, a set of users
    can be granted membership via the M2M relationship — these members
    are allowed to view and interact with the project's issues.

    The M2M 'members' relationship uses an auto-generated join table
    called 'project_member' (controlled by the 'through' argument).
    This table has two FK columns: project_id and user_id.
    """

    # ── Primary Key ───────────────────────────────────────────────────
    id: uuid.UUID = fields.UUIDField(pk=True, default=uuid.uuid4)

    # ── Core Fields ───────────────────────────────────────────────────
    name: str = fields.CharField(max_length=255)
    description: str | None = fields.TextField(null=True)

    # ── Relationships ─────────────────────────────────────────────────
    # FK → User: every project has exactly one owner.
    # related_name="owned_projects" means user.owned_projects gives all
    # projects where this user is the owner.
    # on_delete=CASCADE: if the owner user is deleted, their projects
    # are also deleted. This is a deliberate business decision.
    owner: fields.ForeignKeyRelation["User"] = fields.ForeignKeyField(   # type: ignore[name-defined]  # noqa: F821
        model_name="models.User",
        related_name="owned_projects",
        on_delete=fields.CASCADE,
    )

    # M2M → User: a project can have many member users.
    # Tortoise creates the join table automatically:
    #   CREATE TABLE project_member (
    #       project_id UUID REFERENCES projects(id),
    #       user_id    UUID REFERENCES users(id)
    #   );
    # related_name="member_projects" means user.member_projects gives all
    # projects the user is a member of.
    # NOTE: The owner is NOT automatically a member — that check is
    # done in the service layer (owner OR member grants access).
    members: fields.ManyToManyRelation["User"] = fields.ManyToManyField(   # type: ignore[name-defined]  # noqa: F821
        model_name="models.User",
        related_name="member_projects",
        through="project_member",   # explicit join table name
    )

    # ── Timestamps ────────────────────────────────────────────────────
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    # ── Reverse Relations ─────────────────────────────────────────────
    issues: fields.ReverseRelation["Issue"]   # type: ignore[name-defined]  # noqa: F821

    class Meta:
        table = "projects"

    def __str__(self) -> str:
        return f"<Project id={self.id} name={self.name!r}>"
