# Migration plan and approval gate

## Current state

The expected current head is `f3a7c9d2e610`, with parent `a82f9c614d30`. The migration is additive and creates `organization_member_requests` with its foreign keys, checks, and indexes. Existing organization onboarding and auth remain FastAPI-managed. Local inspection found a linear revision graph; PostgreSQL execution remains unverified.

## Required preflight

Before any cloud migration, the owner must identify the exact Supabase project/environment and approve the displayed target. Then, using a read-only/inspection connection first:

1. Record project ref/host privately (redact credentials in reports), database name, schemas, current `alembic_version`, and table names.
2. Confirm the target is the intended empty/new application database or explicitly document all pre-existing application objects and data. Do not alter Supabase-managed schemas.
3. Confirm a fresh provider backup/PITR recovery point and a separate verified export where available.
4. Confirm the repository graph has one head, current revision is an expected ancestor, and SQL review is complete.
5. Apply only after explicit approval, using Direct PostgreSQL connection, with logs that redact URL/password. Never use the production/runtime request path for migration.
6. Verify revision, schema, constraints, indexes, and row preservation; stop on any unrecognized object, revision, or discrepancy.

No target has been supplied, no Supabase data/schema was examined, and no cloud change is approved by this document. The exact SQL and target report must be presented before asking for migration approval.

## Safe local rehearsal

Use a newly created disposable PostgreSQL database or isolated disposable Supabase branch after credentials and target safety are confirmed. Run `alembic upgrade head`, inspect resulting schema, then exercise downgrade/recovery only on disposable data. Never run the repository test fixture against a shared or original database: it drops tables. The original SQLite database is outside this task's write scope and was not modified.
