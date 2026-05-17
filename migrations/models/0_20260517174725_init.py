from tortoise import BaseDBAsyncClient

RUN_IN_TRANSACTION = True


async def upgrade(db: BaseDBAsyncClient) -> str:
    return """
        CREATE TABLE IF NOT EXISTS "users" (
    "id" UUID NOT NULL PRIMARY KEY,
    "email" VARCHAR(255) NOT NULL UNIQUE,
    "username" VARCHAR(100) NOT NULL UNIQUE,
    "password_hash" VARCHAR(255) NOT NULL,
    "created_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updated_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS "idx_users_email_133a6f" ON "users" ("email");
COMMENT ON TABLE "users" IS 'Represents a registered user of the system.';
CREATE TABLE IF NOT EXISTS "projects" (
    "id" UUID NOT NULL PRIMARY KEY,
    "name" VARCHAR(255) NOT NULL,
    "description" TEXT,
    "created_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updated_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "owner_id" UUID NOT NULL REFERENCES "users" ("id") ON DELETE CASCADE
);
COMMENT ON TABLE "projects" IS 'A project groups related issues together.';
CREATE TABLE IF NOT EXISTS "issues" (
    "id" UUID NOT NULL PRIMARY KEY,
    "title" VARCHAR(500) NOT NULL,
    "description" TEXT,
    "status" VARCHAR(20) NOT NULL DEFAULT 'TODO',
    "priority" VARCHAR(10) NOT NULL DEFAULT 'MEDIUM',
    "due_date" DATE,
    "is_deleted" BOOL NOT NULL DEFAULT False,
    "created_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updated_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "assignee_id" UUID REFERENCES "users" ("id") ON DELETE SET NULL,
    "project_id" UUID NOT NULL REFERENCES "projects" ("id") ON DELETE CASCADE,
    "reporter_id" UUID NOT NULL REFERENCES "users" ("id") ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS "idx_issues_status_06c746" ON "issues" ("status");
CREATE INDEX IF NOT EXISTS "idx_issues_priorit_47f385" ON "issues" ("priority");
CREATE INDEX IF NOT EXISTS "idx_issues_due_dat_57d21f" ON "issues" ("due_date");
CREATE INDEX IF NOT EXISTS "idx_issues_created_cf12a6" ON "issues" ("created_at");
COMMENT ON COLUMN "issues"."status" IS 'TODO: TODO\nIN_PROGRESS: IN_PROGRESS\nDONE: DONE';
COMMENT ON COLUMN "issues"."priority" IS 'LOW: LOW\nMEDIUM: MEDIUM\nHIGH: HIGH\nCRITICAL: CRITICAL';
COMMENT ON TABLE "issues" IS 'Represents a single task / bug / feature request inside a project.';
CREATE TABLE IF NOT EXISTS "issue_activities" (
    "id" UUID NOT NULL PRIMARY KEY,
    "field" VARCHAR(100) NOT NULL,
    "old_value" TEXT,
    "new_value" TEXT,
    "created_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "actor_id" UUID NOT NULL REFERENCES "users" ("id") ON DELETE RESTRICT,
    "issue_id" UUID NOT NULL REFERENCES "issues" ("id") ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS "idx_issue_activ_created_884b54" ON "issue_activities" ("created_at");
CREATE INDEX IF NOT EXISTS "idx_issue_activ_issue_i_ae9390" ON "issue_activities" ("issue_id", "created_at");
COMMENT ON TABLE "issue_activities" IS 'An immutable record of a single field change on an Issue.';
CREATE TABLE IF NOT EXISTS "aerich" (
    "id" SERIAL NOT NULL PRIMARY KEY,
    "version" VARCHAR(255) NOT NULL,
    "app" VARCHAR(100) NOT NULL,
    "content" JSONB NOT NULL
);
CREATE TABLE IF NOT EXISTS "project_member" (
    "projects_id" UUID NOT NULL REFERENCES "projects" ("id") ON DELETE CASCADE,
    "user_id" UUID NOT NULL REFERENCES "users" ("id") ON DELETE CASCADE
);
CREATE UNIQUE INDEX IF NOT EXISTS "uidx_project_mem_project_32aa24" ON "project_member" ("projects_id", "user_id");"""


async def downgrade(db: BaseDBAsyncClient) -> str:
    return """
        """


MODELS_STATE = (
    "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"
)
