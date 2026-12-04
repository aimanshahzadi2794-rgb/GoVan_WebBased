# Backup, recovery, and blockers

## Backup and recovery

- Keep the original SQLite database and existing backups untouched. Do not copy user/bookings/account data to Supabase during Phase 0.1.
- Before any approved cloud migration, establish provider backup/PITR coverage and export the target using a provider-supported PostgreSQL backup path. Verify the artifact can be read/restored into a disposable database.
- Record current Alembic revision, table/row counts, and schema inventory before and after. Preserve migration logs with credentials redacted.
- On failure, stop writes and preserve logs. Restore only to an isolated target first; do not drop/recreate or reset the original. Once new business data exists, favor a reviewed forward repair over a destructive downgrade.

## Blockers before cloud migration

1. The owner configured the private URL and root certificate. DNS and TLS hostname/certificate verification passed, but PostgreSQL authentication and catalog inspection remain blocked by the unavailable psycopg binary wheel.
2. Python 3.11, used by CI and recommended for the reproducible venv, is unavailable locally. `psycopg[binary]` is already declared but absent globally; the disposable venv package download timed out.
3. No authenticated PostgreSQL target/catalog is available yet, and no separate disposable PostgreSQL target is available to validate migrations; `govan-dev` must not be used for destructive tests.
4. Booking duplicate-request concurrency has no PostgreSQL-safe database uniqueness/serialization contract yet.
5. Case-insensitive user email uniqueness and existing duplicate-email collision handling require a preflight/design decision before changing the constraint.
6. Live PostgreSQL validation is required for enum and partial unique index migrations, boolean defaults, row locks, and connection pooling.

The prepared configuration is not loaded by normal backend startup or tests. A read-only Supabase preflight will begin only after the private password/CA setup is confirmed. Any cloud migration requires a separately reviewed target inventory and explicit approval.