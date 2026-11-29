# Database and Integration Audit

## SQLite repair evidence reused from the prior task

- **Configured database:** `C:\Users\Hp\Desktop\travelease\GoVan_WebBased-main\backend\govan.db` (default from `app/database.py`, unless overridden by `DATABASE_URL`).
- **Backup:** a timestamped backup was created in the prior repair task before repair. Its exact path is not present in the audit context available here; do not infer or invent it. Consult the prior repair report/backup directory before any future database operation.
- **Migration chain:** `f9ede49136c8` → `b85a1479640d` → `d7c2a91b4e60` → `c4e7b219a830` → `e28fd54a9b17` (head).
- `b85a1479640d_add_synthetic_dataset_schema.py` already adds `users.is_synthetic`; no duplicate migration was created.
- After repair, Alembic reported head `e28fd54a9b17`; `alembic check` found no pending metadata operations. Prior TestClient checks returned 200 from `/auth/bootstrap-status` and 401 for deliberately nonexistent login (instead of schema-error 500).
- Prior focused tests: auth + organizations, **13 passed**.

## Prior preservation counts

Reported pre/post row counts were equal:

| Table | Before | After |
|---|---:|---:|
| users | 45 | 45 |
| organizations | 1 | 1 |
| vehicles | 3 | 3 |
| routes | 3 | 3 |
| stops | 14 | 14 |
| trips | 3 | 3 |
| bookings | 30 | 30 |
| guardian_links | 30 | 30 |
| trip_locations | 6 | 6 |
| trip_stop_events | 4 | 4 |
| notifications | 1 | 1 |

The prior verification also reported common columns matched the pre-repair backup. The earlier state was inconsistent during observation: the initial schema appeared behind, then a later check found head/current tables; a direct upgrade attempt encountered an existing `dataset_import_map`. The final repair used a verified backup/schema comparison and stamped the current head only after verifying the schema. This history makes a fresh read-only status check advisable before any later migration, but no migration is authorized or performed here.

## Model/table inventory

Core models include organizations, users, password reset tokens, guardian links, vehicles, routes, stops, trips, trip locations, trip stop events, bookings, schools/service areas, transport profiles, dataset import/source/profile detail tables, trip labels, emergency alerts, notifications, maintenance records, and activity logs.

## Cross-layer integration findings

- Backend stores trip locations/events and notifications; PWA clients use corresponding endpoints.
- Flutter role screens currently store transport state in a process-local mock repository, so these UI actions do not reach the DB.
- Organization sign-up does not reach organization create API from the public website; it redirects to admin UI.
- PWA/Admin tokens are localStorage values; Flutter auth token uses platform secure storage.
- No new DB inspection or write occurred during this audit.
