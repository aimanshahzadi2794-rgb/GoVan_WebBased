# GoVan Phase 0.1: PostgreSQL compatibility audit

## Scope and baseline

This is a local code audit and foundation change only. The first Phase 0.1 validation was mistakenly run in a detached worktree at partner commit `222627f1c2b609f994b1ab198e4897719b0c42b1`, rather than the primary stable checkout at `801c40d99484b451f3c25e4aa0f77178980d5d9e`. The partner commit changes authentication code and seven backend test files relative to the stable commit. The focused database URL test and `database.py`/`models.py` source changes were separately checked against the stable source; the stable `.env.example`'s Super Admin bootstrap-token example must be retained. The Phase 0 and SRS audit documents are preserved. The owner later selected the development project and a read-only SSLRequest/TLS handshake was completed with certificate and hostname verification. No authenticated database session or catalog inspection completed, and no cloud migration was run.

## Existing support

- FastAPI continues to own authentication and JWT sessions. SQLAlchemy is the persistence layer; Alembic is the schema authority for deployed databases.
- `backend/app/database.py` reads `DATABASE_URL`, normalizes standard PostgreSQL URLs to `postgresql+psycopg`, and has SQLite-specific connection options and foreign-key activation.
- `psycopg[binary]` is already in `backend/requirements.txt`; no driver dependency was needed.
- `backend/alembic/env.py` uses the configured SQLAlchemy engine and enables batch rendering only for SQLite. `main.py`'s legacy schema patcher is gated to SQLite and production checks the Alembic revision.
- The current Alembic graph is linear and ends at `f3a7c9d2e610`, whose parent is `a82f9c614d30`. PostgreSQL execution of this graph could not be verified without a PostgreSQL target.

## Portability findings

- Existing types are mostly portable: integer primary/foreign keys, strings, booleans, dates/timestamps, JSON, and floats. The organization type and user role are SQLAlchemy enums; the organization-application migration refers to the existing PostgreSQL `organizationtype` enum with `create_type=False`.
- Application and member-request migrations use matching partial unique indexes for SQLite and PostgreSQL. PostgreSQL expression indexes and enum creation still require live migration validation.
- Several ORM boolean defaults used string `"0"`; these were changed to SQLAlchemy `false()` so metadata DDL compiles portably. Existing Alembic revisions already use typed false defaults where they add booleans.
- SQLite PRAGMAs and `BEGIN IMMEDIATE` are dialect-gated. PostgreSQL booking approval locks trip and vehicle rows with `FOR UPDATE`; SQLite obtains a write lock first. This does not make the systems equivalent under concurrency.
- The duplicate check before a new date-specific booking request has no corresponding unique database constraint or PostgreSQL serialization lock. Concurrent duplicate requests can race on PostgreSQL; this is a known correctness blocker before relying on concurrent production booking traffic. Defining its business key and migration behavior is deferred for explicit design.
- Existing unique email index is case-sensitive at the database level; application paths normalize/look up case-insensitively. A case-insensitive unique migration needs collision preflight and is not included.
- The SQLite test fixture drops and recreates tables with `metadata.create_all`; it must never be pointed at shared PostgreSQL. PostgreSQL tests need a disposable database/schema and explicit opt-in.

## Local code changes

Remote PostgreSQL URLs now fail closed unless `sslmode` is `require`, `verify-ca`, or `verify-full`; local loopback PostgreSQL remains usable without TLS for development. `require` encrypts the connection but does not validate server identity; prefer `verify-full` with the provider's CA bundle when available. `.env.example` now shows only a placeholder and identifies server-side configuration. Added focused URL validation tests.

## Not verified

No local PostgreSQL server, Docker, `psql`, `pg_isready`, `DATABASE_URL`, or ignored `backend/.env` was available. Therefore PostgreSQL DDL, query behavior, locking, pooler compatibility, Supabase grants/RLS, and cloud TLS certificate validation remain unverified. Do not describe SQLite suite success as PostgreSQL validation.
