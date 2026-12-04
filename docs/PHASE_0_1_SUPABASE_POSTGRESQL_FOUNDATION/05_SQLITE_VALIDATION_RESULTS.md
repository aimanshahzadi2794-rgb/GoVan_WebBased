# SQLite validation results

## Environment

The application test fixture creates a fresh temporary SQLite DB per test and uses `Base.metadata.create_all`; it does not migrate or touch the user's original DB. The original project database was not opened or modified during this phase.

## Results

- `python -m pytest -q tests/test_database_url.py`: **11 passed**.
- Stable baseline at `801c40d99484b451f3c25e4aa0f77178980d5d9e`, primary checkout with no tracked changes: **120 passed** (`python -m pytest -q -p no:cacheprovider`, 572.56s). This confirms the previously reported stable test result.
- Isolated clean source snapshot exported from commit `801c40d99484b451f3c25e4aa0f77178980d5d9e` into the system temp directory: **120 passed** (`python -m pytest -q -p no:cacheprovider`, 302.65s), using the same installed interpreter/dependencies.
- The earlier detached partner worktree run produced **56 passed, 71 failed, 1 xfailed** from a different checkout at `222627f1c2b609f994b1ab198e4897719b0c42b1`. It also had a permission error collecting pytest artifact directories. That result is not the stable baseline: partner changes modified authentication and seven backend test files, and included stale migration-head/fixture and response expectations.
- Post-integration full suite in the primary checkout: **131 passed, zero failed** (`python -m pytest -q -p no:cacheprovider`, 529.12s). The 131 count is the original 120 plus 11 database URL cases. There were 491 warnings, primarily the existing `python-jose` UTC deprecation plus the test-only ephemeral-secret warning.
- Phase 0.1C rerun on the primary checkout: **131 passed, zero failed** (`python -m pytest -q -p no:cacheprovider`, 537.98s; 491 warnings). `DATABASE_URL` was unset and tests used disposable SQLite fixtures.
- Installation recovery SQLite rerun: **131 passed, zero failed** (python -m pytest -q -p no:cacheprovider, 345.67s; 491 warnings); DATABASE_URL was unset.
- Disposable SQLite `alembic upgrade head`: passed through all revisions to `f3a7c9d2e610`; integrity check returned `ok`; `organization_member_requests` exists.
- Disposable SQLite `alembic check`: reported `No new upgrade operations detected.` SQLAlchemy warned that SQLite cannot reflect two expression-based partial indexes, so this is not a complete PostgreSQL schema comparison.
- `python -m alembic heads`: one head, `f3a7c9d2e610`, parent `a82f9c614d30`.

These results validate SQLite/application behavior only, not PostgreSQL.

## Limits

SQLite cannot validate PostgreSQL enum DDL, partial index DDL, JSON semantics, server-side boolean defaults, transaction isolation, `FOR UPDATE`, pooler behavior, or TLS certificates. The SQLite schema is not evidence of a successful Supabase migration.
