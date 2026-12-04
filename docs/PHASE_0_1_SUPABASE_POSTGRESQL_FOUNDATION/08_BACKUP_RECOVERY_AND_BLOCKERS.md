# Backup, recovery, and blockers

## Backup and recovery

- Keep the original SQLite database and existing backups untouched. Do not copy user/bookings/account data to Supabase during Phase 0.1.
- Before any approved cloud migration, establish provider backup/PITR coverage and export the target using a provider-supported PostgreSQL backup path. Verify the artifact can be read/restored into a disposable database.
- Record current Alembic revision, table/row counts, and schema inventory before and after. Preserve migration logs with credentials redacted.
- On failure, stop writes and preserve logs. Restore only to an isolated target first; do not drop/recreate or reset the original. Once new business data exists, favor a reviewed forward repair over a destructive downgrade.

## Blockers before cloud migration

1. The owner identified the dedicated `govan-dev` project and Session pooler, but no password or CA certificate has been configured privately. Cloud schema/security state remains unknown.
2. Python 3.11, used by CI and recommended for the reproducible venv, is unavailable locally. `psycopg[binary]` is already declared but no PostgreSQL driver is installed in the global Python environment.
3. No separate disposable PostgreSQL target is available to validate migrations; `govan-dev` is not to be used for destructive tests.
4. Booking duplicate-request concurrency has no PostgreSQL-safe database uniqueness/serialization contract yet.
5. Case-insensitive user email uniqueness and existing duplicate-email collision handling require a preflight/design decision before changing the constraint.
6. Live PostgreSQL validation is required for enum and partial unique index migrations, boolean defaults, row locks, and connection pooling.

The prepared configuration is not loaded by normal backend startup or tests. A read-only Supabase preflight will begin only after the private password/CA setup is confirmed. Any cloud migration requires a separately reviewed target inventory and explicit approval.