# Phase 1 Backend Migration Readiness

**Status:** Alembic and migration-safety foundation implemented. No cloud migration or PostgreSQL instance migration was performed.
**Architecture:** Option B preserved: FastAPI remains the only business API, current FastAPI JWT auth remains in place, SQLAlchemy remains the ORM, and clients continue calling FastAPI. No Supabase Auth or direct client database access was introduced.
**Date:** 2026-11-25

## Implemented changes

- Added Alembic configuration at `backend/alembic.ini`, environment at `backend/alembic/env.py`, migration template and versioned migrations.
- Added SQLAlchemy metadata naming conventions for primary keys, foreign keys, indexes, unique constraints and checks.
- Added `psycopg` 3 and Alembic requirements without upgrading unrelated packages.
- Added environment URL resolution: local SQLite remains the default, `postgresql://` is normalized to `postgresql+psycopg://`, SQLite-only options are isolated to SQLite, and PostgreSQL gets pre-ping plus configurable bounded pooling (`DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `DB_POOL_TIMEOUT`, `DB_POOL_RECYCLE`). No credentials are embedded in the repository.
- Enabled SQLite foreign-key enforcement and a 30-second busy timeout for engines created through the backend helper. The existing database files were not rewritten to toggle this connection setting.
- Removed schema creation/patching from module import. Development schema creation is explicit via `GOVAN_AUTO_CREATE_SCHEMA=1`, and is rejected in `GOVAN_ENV=production`. Production startup checks the `alembic_version` marker against the migration head and fails clearly if missing or behind; it never runs migrations automatically.
- Preserved `ensure_sqlite_schema()` as SQLite-only compatibility code, reachable only through the explicit development startup setting. Alembic is the migration authority for fresh databases and controlled deployments.
- Changed the test fixture to use an isolated temporary SQLite database per test process and the same foreign-key-enabled engine helper. The repository's `backend/test_govan.db` is no longer used by the fixture.
- Made booking capacity writes serialize at the database level: SQLite begins `BEGIN IMMEDIATE` before route reads; PostgreSQL uses `READ COMMITTED` set transaction-locally by `get_db()` before auth queries, then locks the assigned vehicle row with `SELECT ... FOR UPDATE` before counting and inserting. The API payload/response contract did not change.
- Added a concurrent capacity-boundary regression test. The existing all-confirmed-bookings-per-route rule remains the model; no service date, route-run, segment-occupancy, approval or idempotency semantics were invented.
- Removed a duplicate `unique=True` declaration for notification `event_key` from ORM metadata while retaining its explicit named unique constraint. Existing SQLite DDL has both the named and unnamed copies; uniqueness semantics remain in place.

## Baseline schema and existing database inspection

**CURRENT:** SQLAlchemy metadata has 15 application tables: `organizations`, `users`, `password_reset_tokens`, `guardian_links`, `vehicles`, `routes`, `stops`, `trips`, `trip_locations`, `trip_stop_events`, `bookings`, `emergency_alerts`, `notifications`, `maintenance_records`, and `activity_logs`.

The original SQLite files were opened read-only before implementation:

- `backend/govan.db`: all 15 tables present; row counts: organizations 1, users 45, vehicles 3, routes 3, stops 14, bookings 30, guardian links 30, trips 3, trip locations 6, trip stop events 4, notifications 1, and 0 rows in password reset tokens, emergency alerts, maintenance records and activity logs. `PRAGMA foreign_key_check` returned no rows; no duplicate vehicle plates were found; the connection reported `PRAGMA foreign_keys = 0`.
- `backend/test_govan.db`: empty (no application tables), and `PRAGMA foreign_keys = 0`.
- No original database file was used for a migration or test write. All Alembic and test operations used temporary database files/copies.

**Reconciled schema:** The baseline now declares global `vehicles.plate_number` uniqueness as a named `UniqueConstraint`, matching the physical table-level constraint in the existing SQLite files. ORM metadata uses the same constraint semantics. Both protected local databases pass the read-only schema verifier; no adoption stamp or migration was applied. The schema verifier permits an absent or empty `alembic_version` marker but fails closed on schema drift or a non-empty version marker.

Constraint names on legacy SQLite tables may be unnamed even when the new metadata convention supplies names; the comparison found no other semantic column/FK/index differences. The current database's old duplicate event-key declaration is the noted metadata cleanup. The original database remains unversioned and was not stamped.

## Migration files and behavior

- Baseline: `backend/alembic/versions/f9ede49136c8_baseline_current_application_schema.py`. It creates the 15-table schema including global vehicle plate uniqueness. Its downgrade intentionally raises: dropping baseline tables would destroy application data, so restore a verified backup instead.
- The local migration graph has one head, `f9ede49136c8`. The unused local `aa46d300ed7a` follow-up was removed after owner confirmation that it had not been deployed.
- Read-only verifier: `backend/scripts/verify_schema.py`. It compares the 15 application tables against ORM metadata and runs `PRAGMA foreign_key_check`; it does not stamp or migrate the target.
- `alembic/env.py` imports the actual model metadata, reads the resolved `DATABASE_URL`, enables type comparison and supports offline SQL rendering. SQLite migrations use Alembic batch mode when needed.
- Naming conventions: `pk_<table>`, `fk_<table>_<column>_<target>`, `ix_<table>_<column>`, `uq_<table>_<column>`, and `ck_<table>_<constraint>`.

## Commands

Run commands from `backend/`.

### Fresh local SQLite database

```powershell
$env:DATABASE_URL = "sqlite:///./govan-local.sqlite"
alembic upgrade head
alembic current
alembic check
```

The relative URL is relative to the current working directory. With no `DATABASE_URL`, the application's default remains anchored to `backend/govan.db`.

### Existing unversioned SQLite database

Do **not** point `alembic upgrade head` at an unversioned database with tables: the baseline creates tables and is not an in-place upgrade. First make and verify an immutable backup and run the read-only verifier. For an unstamped existing database that passes exact verification, the owner may separately approve this adoption sequence:

```powershell
$env:DATABASE_URL = "sqlite:///./govan-copy.sqlite"
python scripts/verify_schema.py .\govan.db
alembic stamp f9ede49136c8
alembic upgrade head
alembic check
```

This sequence was run only on a temporary copy of `backend/govan.db`. It added the migration marker and unique plate index to the copy, and `alembic check` reported no pending operations. **The repository's original `backend/govan.db` was not stamped or migrated.** Revalidate schema and data immediately before any future cutover; never stamp based only on this earlier snapshot.

### Development startup schema option

For throwaway/local SQLite development only:

```powershell
$env:GOVAN_ENV = "development"
$env:GOVAN_AUTO_CREATE_SCHEMA = "1"
uvicorn app.main:app --reload
```

The default is `GOVAN_AUTO_CREATE_SCHEMA=0`; startup will not create or patch tables. Prefer `alembic upgrade head` for a fresh development database. The compatibility `seed.py` still invokes SQLAlchemy `create_all()` and SQLite patches directly; it remains a local demo helper and must not be used as a production migration or to mark a database as Alembic-current.

### PostgreSQL / Supabase configuration

Install the declared backend requirements, then provide a secret database URL through the deployment environment (do not commit it):

```text
DATABASE_URL=postgresql://<user>:<password>@<host>:5432/<database>?sslmode=require
GOVAN_ENV=production
GOVAN_AUTO_CREATE_SCHEMA=0
GOVAN_SECRET_KEY=<separately-managed-random-secret>
DB_POOL_SIZE=5
DB_MAX_OVERFLOW=10
DB_POOL_TIMEOUT=30
DB_POOL_RECYCLE=1800
```

The application normalizes the URL to psycopg 3. Use the provider's documented direct/session/transaction pooler endpoint for the selected deployment. The app uses no persistent session variables for tenant context; PostgreSQL `READ COMMITTED` is set with a transaction-scoped command before authentication's first query, which is compatible with transaction-scoped connections. Run schema changes as a controlled release task:

```powershell
alembic upgrade head
alembic current
alembic check
```

Production startup then verifies that the Alembic revision marker equals the code's current head. This checks the revision marker, not every hand-edited DDL detail; review `alembic check` in release validation.

Offline SQL can be generated without connecting to a database:

```powershell
$env:DATABASE_URL = "sqlite:///./govan-local.sqlite"
alembic upgrade head --sql
```

Offline output does not run the duplicate-plate preflight query. For a PostgreSQL offline script, the psycopg driver package must be installed so SQLAlchemy can load its dialect; PostgreSQL SQL generation was not run in this environment.

## Test results

**Baseline before implementation:** `python -m pytest -q` from an isolated temporary copy of `backend/`: **71 passed**, 314 warnings, 242.08 seconds. The original repository test fixture used `drop_all()` on `test_govan.db`; the baseline copy ensured that destructive fixture touched only a temporary copy.

**Final:** `python -m pytest -q` from `backend/` after all implementation changes and changing the fixture to a generated temporary database: **72 passed**, 319 warnings, 256.38 seconds. Warnings were the existing ephemeral development JWT secret warning and `python-jose` use of deprecated `datetime.utcnow()`.

Additional checks:

- `alembic upgrade head` and `alembic check` on a new temporary SQLite file: passed; no metadata drift.
- Read-only schema verifier accepted both the local application DB and supplied backup; neither database was stamped or migrated during baseline reconciliation.
- Fresh-schema verification creates all 15 application tables with plate uniqueness. `alembic check` reports no unexpected metadata changes. Baseline downgrade intentionally refuses destructive table removal.
- Development startup with explicit schema initialization on a temporary SQLite file: `GET /health` returned 200 and all 15 tables were initialized.
- Production startup against an unversioned temporary DB: failed clearly with the expected “Database schema is not managed by Alembic” error.
- PostgreSQL dialect compilation of the vehicle `SELECT ... FOR UPDATE` query and PostgreSQL URL normalization: passed.
- No PostgreSQL server was available; no real PostgreSQL or Supabase integration test was run. The psycopg package was added to requirements but was not installed during this task.

## Remaining blockers before Supabase setup / Phase 2

1. Review the live source SQLite file again, create encrypted backups and perform duplicate/orphan/tenant validation before any real stamping or copy.
2. Decide a safe deployment-controlled first-admin bootstrap for PostgreSQL. Current registration retains SQLite `BEGIN IMMEDIATE` only; PostgreSQL still has a first-admin count-then-insert race. Auth contract was intentionally not changed in this phase.
3. Run the migrations against a disposable PostgreSQL instance and verify enum, JSON, FK, pooling, transaction-local isolation and rollback behavior with the actual Supabase connection mode.
4. Set RPO/RTO, off-site backup and restore-drill requirements; no hosted project or backup policy exists yet.
5. Decide child-location retention, GPS indexes/partitioning, and the future dated trip/route-segment reservation model before a real pilot.
6. Add reviewed integrity constraints only after executing the queries in `DATABASE_INTEGRITY_FINDINGS.md` against a current copy and resolving any offending rows.

## Scope confirmation

Only backend requirements, Alembic/backend files, backend tests, and the two Phase 1 documentation files were changed. No React, Flutter, dataset, real environment file, Supabase project, or original SQLite database was modified. No actual migration or database credential was used.
