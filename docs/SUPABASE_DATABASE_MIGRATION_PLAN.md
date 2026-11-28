# GoVan Database Migration Plan: SQLite to Supabase PostgreSQL

**Status:** PROPOSED plan based on the CURRENT repository implementation. No migration was executed.
**Classification:** `CURRENT` = repository/database evidence; `PROPOSED` = target plan; `UNKNOWN` = requires data/product decision.

## 1. Current database and schema

**CURRENT:** `backend/app/database.py` reads `DATABASE_URL`, defaults to `backend/govan.db`, creates a SQLAlchemy engine and synchronous sessions. `backend/app/main.py` calls `Base.metadata.create_all()` and then `ensure_sqlite_schema()`. That helper exits for non-SQLite dialects, and otherwise issues `PRAGMA`, conditional `ALTER TABLE`, and `CREATE INDEX IF NOT EXISTS`. `backend/app/routers/auth.py` also uses SQLite `BEGIN IMMEDIATE` when attempting first-admin registration. No Alembic directory, configuration, migration versions, Postgres driver, or Supabase configuration was found.

The read-only inspected `backend/govan.db` has these 15 application tables. `PRAGMA foreign_key_check` was empty on current stored rows. `PRAGMA foreign_keys` on the inspection connection was `0`. The application setup contains no SQLite connection hook enabling foreign keys; SQLite does not enforce declared FK constraints on that connection by default. This setting is per-connection, so validate the app's actual connection behavior when performing a future audit.

| Table | Current fields / relations (summary) |
|---|---|
| `organizations` | Integer ID, name, enum type, contact email, active flag, created timestamp. Parent for users, vehicles and routes. |
| `users` | Integer ID, unique email, bcrypt hash, enum role, active flag, name/contact/license fields, nullable organization FK (`SET NULL`), nullable vehicle FK. Roles include platform admins, org/fleet managers, driver, passenger, guardian. |
| `password_reset_tokens` | Integer ID, user FK (`CASCADE`), unique hash, expiry, used/created timestamps. |
| `guardian_links` | Integer ID, guardian and passenger user FKs (`CASCADE`), relationship label; unique guardian/passenger pair. No DB-level role/org consistency constraint. |
| `vehicles` | Integer ID, unique plate, type/fuel/ownership/status strings, integer capacity/odometer, compliance dates, nullable organization FK (`SET NULL`). |
| `routes` | Integer ID, name, pickup/drop time strings, JSON weekdays, valid dates, nullable organization FK (`SET NULL`), nullable vehicle FK. |
| `stops` | Integer ID, route FK, name, Float lat/lng, integer sequence. No uniqueness on `(route_id, sequence)`. |
| `trips` | Integer ID, route and driver FKs, status string, created/start/end and last-location fields. Organization is indirect through route. |
| `trip_locations` | Integer ID, trip FK, Float lat/lng, recorded timestamp. No event ID, accuracy or source column in the history table. |
| `trip_stop_events` | Integer ID, trip FK, nullable stop FK (`SET NULL`), arrival/departure timestamps. No attendance/student event. |
| `bookings` | Integer ID, passenger and route FKs, nullable boarding/dropoff stop FKs (`SET NULL`), status string, created timestamp. No run date, approval, idempotency key or payment. |
| `emergency_alerts` | Integer ID, raising user FK, nullable trip FK, nullable coordinates, status and created timestamp. |
| `notifications` | Integer ID, user FK (`CASCADE`), title/message/type, nullable trip/alert FKs (`SET NULL`), unique event key, created/read timestamps. |
| `maintenance_records` | Integer ID, vehicle FK, title/category/status, due/completion date, odometer, Float cost, notes and created timestamp. Use fixed precision for any future monetary persistence. |
| `activity_logs` | Integer ID, nullable actor/org FKs (`SET NULL`), action/entity identifiers, JSON details, created timestamp. |

SQLAlchemy primary keys use integer autoincrement behavior. `JSON` is used for `routes.days_of_week` and `activity_logs.details`. Most timestamp fields use Python UTC-aware default callables but `DateTime` columns are not explicitly `timezone=True`; existing stored SQLite timestamps may be naive. Status/category values are mostly strings rather than DB enums/check constraints. ORM and database cascades are mixed.

## 2. PostgreSQL compatibility assessment

**Likely portable with explicit validation:** integer PK/FKs, `String`, `Text`, `Boolean`, `Date`, `Float`, `DateTime`, SQLAlchemy JSON, unique constraints and ordinary joins. Use PostgreSQL identity/sequence defaults and preserve IDs during copy.

**Requires explicit work:**

- Remove SQLite-only schema patch execution from PostgreSQL startup; `create_all()` must not be treated as the migration mechanism.
- Replace first-admin `BEGIN IMMEDIATE` assumptions with a dialect-independent transaction and DB-enforced single-bootstrap rule or a deployment bootstrap command. Concurrent registration under PostgreSQL is not guarded by the SQLite lock path.
- Decide whether current JSON columns remain JSON/JSONB, normalize, and validate serialized values. PostgreSQL JSON operators differ from SQLite JSON behavior if queries later use them.
- Normalize timestamp interpretation to UTC and decide `TIMESTAMP WITH TIME ZONE`/SQLAlchemy `DateTime(timezone=True)` for new schema. Convert existing naive values under a documented timezone assumption; do not blindly reinterpret.
- Check PostgreSQL enum names/types and SQLAlchemy migration behavior for `UserRole` and `OrganizationType`; safe enum alteration needs ordered migrations. Alternatively use text + check constraints if evolving role lists is expected.
- Confirm `ON DELETE` rules match product retention and audit policies, including tenant deletion and location history. PostgreSQL will enforce FK actions where SQLite may not have.
- PostgreSQL transaction isolation does not, alone, make the current count-then-insert capacity check safe. Add explicit locking/atomic reservation and test concurrent writes.
- Configure production connection pooling and use Supabase's appropriate pooler URL for the selected runtime. Do not use a transaction pooler with unsupported session-level assumptions.
- Review geospatial needs separately: current lat/lng are numeric pairs; PostGIS is not currently required by current SQLAlchemy models. If enabling it, plan extension setup, geometry types/indexes, SRID and data validation as a separate reviewed change.

No raw SQL other than SQLite initialization/locking was found by source search. Application business queries use SQLAlchemy ORM; routing module's external HTTP behavior does not change DB dialect requirements.

## 3. Missing constraints and indexes to decide before cutover

**PROPOSED:** Profile actual query plans, then add only useful indexes, likely including composite indexes such as:

- `users(organization_id, role, is_active)` and normalized/unique email policy if case-insensitive identity is required.
- `routes(organization_id, vehicle_id)`; `stops(route_id, sequence)` with `UNIQUE(route_id, sequence)` if duplicate stop order is invalid.
- `trips(driver_id, status)` and route/date/status once dated trip runs exist.
- `bookings(route_id, status)` and `(passenger_id, status)`; add run/date and segment fields before defining capacity indexes.
- `trip_locations(trip_id, recorded_at, id)` for path fetches and retention operations.
- `trip_stop_events(trip_id, arrived_at)`; `notifications(user_id, read_at, created_at)`; `maintenance_records(vehicle_id, status, due_at)`; `activity_logs(organization_id, created_at)`.

Review/consider CHECK constraints for positive vehicle capacity, nonnegative coordinates within world bounds, valid booking/trip/alert states, date order, and nonnegative costs/odometer. Consider composite tenant consistency using schema redesign or carefully maintained triggers where relationships currently point to rows with independent organization IDs. Add guardian/passenger role consistency and same-org relationship validation at the service layer plus defensible database constraints. Decide whether duplicate active booking per passenger/run/route should be prohibited. Do not add guessed constraints until existing data has been checked.

## 4. Alembic strategy

1. **Inventory first (PROPOSED):** freeze a read-only backup copy of `backend/govan.db`; capture table DDL, indexes, row counts, null counts, max IDs, and orphan/tenant mismatch reports. Reconcile the inspected database against `models.py` and all `ensure_sqlite_schema()` branches. Preserve the original file.
2. **Introduce Alembic (PROPOSED):** add Alembic configuration and an initial baseline revision representing the intended current schema. Review autogenerate output manually; establish naming conventions for PK/FK/unique/check/index objects. Keep startup from mutating schema automatically in production.
3. **SQLite baseline (PROPOSED):** run the baseline against a copy/isolated test DB and confirm `alembic upgrade head` from an empty database plus upgrade from a copy of the current schema. This is a later implementation/verification step, not done in this audit.
4. **Postgres target revisions (PROPOSED):** add explicit revisions for PostgreSQL-specific enums, indexes, constraints, timestamp policy, identity defaults, and any required schema changes. Use expand/backfill/validate/contract for changes that need zero/low downtime.
5. **Environment split (PROPOSED):** separate local SQLite (if retained for simple local development), shared/staging PostgreSQL, and production PostgreSQL URLs/secrets. Migrations run as a controlled release task, not on each app startup. Enable SSL and use a connection pool appropriate to the deployment.
6. **Repeatable rehearsal (PROPOSED):** restore a fresh SQLite backup into a disposable PostgreSQL target repeatedly; record duration, rejects, row counts, and validation checks. Do not use synthetic data to hide real data mismatches.

## 5. Data migration sequence

1. Agree on downtime/maintenance window, source-of-truth freeze, data retention and owner for cutover.
2. Create and checksum an immutable SQLite backup using SQLite's backup mechanism; separately store an encrypted off-host copy. Record database file hash, application revision, row counts and schema snapshot.
3. Apply PostgreSQL schema through Alembic to an empty target; verify extensions only if explicitly required.
4. Export/import in dependency order: organizations; users; password reset tokens; vehicles; routes; stops; guardian links; trips; bookings; alerts; notifications; maintenance records; trip locations; stop events; activity logs. Resolve cyclic references (users.vehicle_id ↔ vehicles) by staged nullable assignment or deferred FK where appropriate.
5. Preserve integer IDs explicitly. Reset PostgreSQL sequences/identity counters above max imported ID. Keep password hashes as opaque bcrypt hash strings only if current login is retained; never export plaintext credentials. Scrub expired/used reset tokens according to retention policy.
6. Convert JSON with strict parse/shape validation; convert all timestamps under the agreed UTC/naive convention; reject or quarantine rows that fail validation rather than silently dropping them.
7. Add indexes/constraints after data copy if this reduces load; run orphan, duplicate, role/org mismatch, route-stop ordering, booking stop/route membership, driver/route org, and tenant-scope reports before enforcing constraints.
8. Validate every table by row count and stable key checksums where feasible, plus representative API response comparisons and domain invariants. No child location should be accessible across tenant/GuardianLink boundaries.
9. Deploy the API to PostgreSQL in staging and run migration, auth, tenant, guardian, driver assignment, location, notification, cancellation, booking-concurrency and rollback rehearsals.
10. For production cutover, stop writes, take final backup, apply delta/full final import, validate, switch backend `DATABASE_URL`, monitor errors/latency and keep the original DB immutable through the agreed rollback period.

## 6. Validation and rollback

**PROPOSED acceptance checks:**

- Alembic revision is at expected head; schema matches intended types, constraints and indexes.
- Every source row is accounted for or has an approved disposition; all sequences exceed their current max ID.
- PostgreSQL FK checks pass; unique constraints pass; tenant consistency and GuardianLink integrity reports are clean.
- UTC round-trip verified for date/time fields; route JSON arrays and activity JSON objects retain shape.
- API smoke/authorization checks prove user, guardian, driver, organization-manager and platform-admin boundaries under PostgreSQL.
- Concurrent booking attempts at the capacity boundary result in at most available seats; retry idempotency is understood.
- GPS volume/retention and query performance measured at expected pilot scale.
- Restore from backup to a fresh project/database demonstrated, with measured RPO/RTO.

**Rollback:** If validation or API health fails before accepting new writes, switch `DATABASE_URL` back to the preserved SQLite source and restore the previous application release. If PostgreSQL has accepted writes, do not simply point back to stale SQLite: pause writes, export/reconcile PostgreSQL delta or restore the pre-cutover backup and re-run controlled cutover. Document the exact decision point and data-loss window. Keep old and new databases non-writable concurrently unless a deliberate replication design exists.

## 7. Backups and recovery

**PROPOSED:** Before a pilot, define encrypted off-site logical exports independent of the provider, tested restore instructions, backup ownership/access logging, retention, and periodic restore drills. For a Free Supabase project, official documentation says automatic backups and PITR are not included and recommends regular exports/off-site backups. Free inactivity pause is also a service-availability risk. Official [backup documentation](https://supabase.com/docs/guides/platform/backups) was checked 2026-11-25. The official [pricing page](https://supabase.com/pricing) currently lists Free database quota and project pause terms and Pro daily backups; re-check those time-sensitive values before deployment.

**UNKNOWN:** Required RPO/RTO and acceptable child location data loss have not been set. Obtain those operational targets before selecting the production tier or retention periods.

## 8. Migration blockers to resolve

- No migration history exists; current schema may have evolved through `create_all()` and ad hoc SQLite `ALTER TABLE` patches.
- Database foreign keys were declared, but SQLite enforcement was off in the inspected connection.
- Booking has no dated run or route segment occupancy, and concurrent capacity reservation is unsafe.
- Nullable organization relationships and some cross-entity tenant invariants exist only in API code.
- Existing timestamp policy is mixed/implicit; historical SQLite values must be audited.
- Current seed/test databases are development artifacts; identify the authoritative data file and exclude test/demo records appropriately before any real data transfer.
- No production backup/restore procedure or RPO/RTO policy was found.
