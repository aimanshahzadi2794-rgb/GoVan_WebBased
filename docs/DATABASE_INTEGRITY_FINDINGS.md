# GoVan Database Integrity Findings

**Scope:** Read-only audit of the original SQLite schema plus implementation findings from Phase 1. No cleanup migration was applied to the original databases.
**Classification:** `CURRENT` = verified in source or read-only database inspection; `PROPOSED` = remediation; `UNKNOWN` = requires a product or data decision.

## 1. Current schema and actual SQLite state

The SQLAlchemy model currently defines 15 application tables:

| Table | Primary key | Foreign-key relationships | Current uniqueness/index evidence |
|---|---|---|---|
| `organizations` | Integer `id` | None | PK index. |
| `users` | Integer `id` | nullable `organization_id` → organizations (`SET NULL`); nullable `vehicle_id` → vehicles | Unique email index; organization index; PK index. `vehicle_id` is not indexed. |
| `password_reset_tokens` | Integer `id` | `user_id` → users (`CASCADE`) | Unique token-hash index and user index; PK index. |
| `guardian_links` | Integer `id` | `guardian_id`, `passenger_id` → users (`CASCADE`) | Unique guardian/passenger pair; both FK columns indexed; PK index. |
| `vehicles` | Integer `id` | nullable `organization_id` → organizations (`SET NULL`) | Global unique plate constraint; organization index; PK index. |
| `routes` | Integer `id` | nullable `organization_id` → organizations (`SET NULL`); nullable `vehicle_id` → vehicles | Organization index; PK index. Vehicle FK is not indexed. |
| `stops` | Integer `id` | `route_id` → routes | PK index. Route FK is not indexed; no unique route/sequence constraint. |
| `trips` | Integer `id` | `route_id` → routes; `driver_id` → users | PK index. Both FKs are not indexed. |
| `trip_locations` | Integer `id` | `trip_id` → trips | Trip index; PK index. |
| `trip_stop_events` | Integer `id` | `trip_id` → trips; nullable `stop_id` → stops (`SET NULL`) | Both FK columns indexed; PK index. |
| `bookings` | Integer `id` | `passenger_id` → users; `route_id` → routes; nullable boarding/dropoff stop → stops (`SET NULL`) | PK index; four FKs have no explicit indexes. |
| `emergency_alerts` | Integer `id` | `raised_by_id` → users; nullable `trip_id` → trips | PK index; FKs not indexed. |
| `notifications` | Integer `id` | `user_id` → users (`CASCADE`); nullable `trip_id` → trips and `alert_id` → alerts (`SET NULL`) | Unique event key; user index; PK index. Trip/alert FKs not indexed. |
| `maintenance_records` | Integer `id` | `vehicle_id` → vehicles | PK index; vehicle FK not indexed. |
| `activity_logs` | Integer `id` | nullable actor → users and organization → organizations (`SET NULL`) | Actor/organization indexes; PK index. |

**CURRENT:** The inspected `backend/govan.db` contained all 15 tables. `PRAGMA foreign_key_check` found no violations in stored rows; the inspected SQLite connection reported `PRAGMA foreign_keys=0`. `backend/test_govan.db` was empty. Both original files were inspected read-only and left untouched. SQLAlchemy's integer primary-key indexes are also explicitly indexed in several tables, which can be redundant for SQLite rowid-backed integer keys; review before pruning any index.

`database.py` now enables `PRAGMA foreign_keys=ON` for connections created through the backend engine factory. This affects subsequent runtime connections but does not repair or rewrite historical rows. Existing SQLite files must be checked before deploying with enforcement enabled.

## 2. SQLite/PostgreSQL migration-specific integrity findings

- **CURRENT:** SQLite FK declarations were present, but the application had not enabled FK enforcement per connection. Empty `foreign_key_check` output is a data snapshot, not evidence that future invalid writes were prevented.
- **CURRENT:** The live database and supplied backup both contain a table-level `UNIQUE (plate_number)` constraint and no duplicate plates. The baseline now represents this global uniqueness invariant directly; the local migration graph has one head. The read-only verifier validates existing schemas without stamping or migrating them.
- **CURRENT:** Original `notifications` DDL has two redundant unique declarations for `event_key` (one named and one unnamed). The ORM now retains one named constraint. No data semantics change is intended.
- **CURRENT:** Table/column declarations use simple FKs and often nullable organization ownership; tenant consistency across related rows is chiefly enforced in FastAPI.
- **CURRENT:** Some lifecycle/status fields are free-form strings. Coordinates use floating-point values. Timestamp columns are plain SQLAlchemy `DateTime`; Python defaults are often timezone-aware UTC, but SQLite persistence can produce naive values.
- **UNKNOWN:** Whether any other deployment database/schema exists beyond these local SQLite files, and whether its shape or records differ.

## 3. Booking concurrency analysis

### Existing rule

**CURRENT:** `POST /bookings/` accepts a route and optional boarding/dropoff stop, verifies route/stop membership and order, counts all `confirmed` bookings for the route, compares that count to the assigned vehicle's capacity, then inserts a confirmed booking. A cancelled booking no longer counts. The API has no run date, trip instance, approval state, reservation expiry, idempotency key or per-segment occupancy.

The original count and insert were separate from any locking transaction. Two requests could both observe one remaining seat and both insert. The vehicle is associated with routes, and the count is per route, not per vehicle across all routes or by passenger segment.

### Implemented backward-compatible protection

- SQLite starts `BEGIN IMMEDIATE` before route reads in the booking handler. SQLite serializes database writers, including separate processes, until the booking transaction commits or rolls back.
- PostgreSQL requests set transaction isolation to `READ COMMITTED` at the start of `get_db()` before authentication reads. Booking then locks the assigned `vehicles` row using `SELECT ... FOR UPDATE`; requests that contend for the same vehicle wait, then the next capacity count sees committed inserts. This uses database row locking, not an in-process mutex, and is intended to coordinate multiple workers.
- A concurrent API test at vehicle capacity 1 verifies one request succeeds and the other receives 400 under SQLite.

**Limit:** No real PostgreSQL server was available for an integration race test. The PostgreSQL lock/isolation path is specified and the locking query compiles for PostgreSQL, but it remains a Phase 2 validation gate. The existing route-wide rule is preserved; it is not a complete reservation model. Multiple routes sharing a vehicle may each count seats separately, and time/segment occupancy cannot be reasoned about without dated route runs and booking segments.

## 4. Validation queries before constraints or cutover

Run against a fresh, access-controlled copy. Adapt quoting for the selected database. These queries are examples for validation, not automatically applied migrations.

### Vehicle plate duplicates and capacity

```sql
SELECT plate_number, COUNT(*) AS row_count
FROM vehicles
GROUP BY plate_number
HAVING COUNT(*) > 1;

SELECT id, plate_number, capacity
FROM vehicles
WHERE capacity IS NULL OR capacity <= 0;
```

### Relationship and tenant consistency

```sql
-- Guardian/passenger role and tenant mismatches (PostgreSQL syntax).
SELECT gl.id, gl.guardian_id, gl.passenger_id
FROM guardian_links gl
JOIN users g ON g.id = gl.guardian_id
JOIN users p ON p.id = gl.passenger_id
WHERE g.role <> 'guardian'
   OR p.role <> 'passenger'
   OR g.organization_id IS DISTINCT FROM p.organization_id;

-- Routes assigned to a vehicle from a different organization.
SELECT r.id AS route_id, r.organization_id, v.id AS vehicle_id, v.organization_id AS vehicle_org
FROM routes r
JOIN vehicles v ON v.id = r.vehicle_id
WHERE r.organization_id IS DISTINCT FROM v.organization_id;

-- Trips whose driver does not belong to the route organization.
SELECT t.id AS trip_id, t.driver_id, r.organization_id AS route_org,
       u.organization_id AS driver_org, u.role
FROM trips t
JOIN routes r ON r.id = t.route_id
JOIN users u ON u.id = t.driver_id
WHERE u.role <> 'driver'
   OR r.organization_id IS DISTINCT FROM u.organization_id;
```

### Booking stop/route membership and basic status checks

```sql
SELECT b.id, b.route_id, b.boarding_stop_id, b.dropoff_stop_id
FROM bookings b
LEFT JOIN stops board ON board.id = b.boarding_stop_id
LEFT JOIN stops dropoff ON dropoff.id = b.dropoff_stop_id
WHERE (b.boarding_stop_id IS NOT NULL AND board.route_id IS DISTINCT FROM b.route_id)
   OR (b.dropoff_stop_id IS NOT NULL AND dropoff.route_id IS DISTINCT FROM b.route_id)
   OR (board.id IS NOT NULL AND dropoff.id IS NOT NULL
       AND dropoff.sequence <= board.sequence);

SELECT id, status FROM bookings WHERE status NOT IN ('confirmed', 'cancelled');
SELECT id, status FROM trips WHERE status NOT IN ('scheduled', 'active', 'completed');
SELECT id, status FROM emergency_alerts WHERE status NOT IN ('open', 'resolved');
```

### Coordinates, costs, ordering and timestamps

```sql
SELECT 'stops' AS source, id FROM stops
WHERE lat NOT BETWEEN -90 AND 90 OR lng NOT BETWEEN -180 AND 180
UNION ALL
SELECT 'trip_locations', id FROM trip_locations
WHERE lat NOT BETWEEN -90 AND 90 OR lng NOT BETWEEN -180 AND 180
UNION ALL
SELECT 'emergency_alerts', id FROM emergency_alerts
WHERE (lat IS NOT NULL AND lat NOT BETWEEN -90 AND 90)
   OR (lng IS NOT NULL AND lng NOT BETWEEN -180 AND 180);

SELECT route_id, sequence, COUNT(*)
FROM stops
GROUP BY route_id, sequence
HAVING COUNT(*) > 1;

SELECT id, cost FROM maintenance_records WHERE cost < 0;
SELECT id, started_at, ended_at FROM trips
WHERE (started_at IS NOT NULL AND ended_at IS NOT NULL AND ended_at < started_at);
```

Before enforcing a stop sequence uniqueness constraint, product owners must confirm that duplicate sequence values are invalid for all existing routes. Before changing timestamps to PostgreSQL `TIMESTAMP WITH TIME ZONE`, determine whether historical SQLite naive values represent UTC or local time; do not shift values until that convention is established.

## 5. Proposed constraints and remediation safety

| Proposed integrity rule | Rationale | Validation required | Safe to introduce now? |
|---|---|---|---|
| Unique `vehicles.plate_number` | Plate identity should not collide; ORM already declared uniqueness. | Duplicate plate query; current source copy had zero. Follow-up migration checks again at execution. | Implemented as a unique index in Alembic; not applied to original SQLite. |
| `vehicles.capacity > 0` | Avoid unusable capacity and division/availability edge cases. | Null/zero/negative capacity query and API/schema behavior review. | Future migration only after data check; not added now. |
| Coordinate range checks | Reject impossible lat/lng input. | Check all stop, location-history and optional alert coordinates. | Future migration; likely safe after clean data, but input validation and current rows need review. |
| Unique `(route_id, sequence)` for stops | Stable ordering and unambiguous sequence. | Duplicate route/sequence query and product confirmation. | Not safe to assume before checking legacy routes. |
| Booking/trip/alert status checks | Prevent invalid free-form state strings. | Enumerate all distinct states and inspect test/demo records. | Future data cleanup/migration; not added. |
| FK indexes on operational joins | Improve delete/update checks and tenant list queries. | Query plans and workload review; verify index sizes/write cost. | Add selectively after profiling; do not blindly index every FK. |
| Guardian role/org consistency | A guardian link should join guardian to passenger within one tenant. | Role/organization mismatch query, including nullable org cases. | Current API validates during link and access; DB constraint design needs schema decision (composite keys or trigger) and cleanup. |
| Driver/route/vehicle organization consistency | Prevent cross-tenant assignment chains. | Route/vehicle, trip/driver/route and user/vehicle assignment queries. | Current creation paths validate much of this in API; future relational constraint or trigger after data audit. |
| Booking passenger/route tenant consistency | Prevent cross-organization passenger reservations. | Join booking → passenger and route and compare organization IDs. | Current booking API checks route vs passenger; database-level design and all historical rows must be checked. |
| Booking stop membership | Boarding/dropoff stop must belong to booking route; dropoff sequence follows boarding. | Query above. | Current API validates create requests; DB constraint needs composite FK or trigger and null semantics decision. |
| Nonnegative maintenance cost/odometer | Prevent invalid operational/financial measurements. | Query negative values; confirm whether cost is currency and choose precision. | Do not add until current data and cost units reviewed. |
| Timestamp consistency and timezone | Avoid ambiguous trip chronology and incorrect UTC conversion. | Inspect timestamp source, serialization, local timezone and historical rows. | Do not reinterpret existing values now. New columns should use explicit UTC-aware policy after agreement. |

## 6. Tenant and security boundary risks

- Organization ownership is nullable on users, vehicles and routes. Platform users intentionally have no organization; operational rows without tenant assignment need explicit policy rather than blanket `NOT NULL` constraints.
- GuardianLink stores two user IDs but no active/revoked state. Link integrity currently depends on API creation checks and role/org checks when reading linked passenger data. No RLS exists in this phase.
- Trip inherits tenant scope through route. A trip's driver organization and any vehicle assignment are separate foreign-key paths; DB FKs alone do not prove they belong to the same organization.
- Booking references a passenger, route and optional stops but does not carry an organization ID. Authorization must join the route/passenger relationships and verify tenant membership.
- Activity logs are useful for operations, but current `details` JSON can contain arbitrary content; define a PII policy and retention before broadening logs.
- Enabling SQLite foreign keys going forward can make old invalid writes fail. This is desirable, but inspect and remediate any historical orphans before relying on it as proof of complete integrity.

## 7. Timestamp policy questions

**CURRENT:** Python code commonly uses `datetime.now(timezone.utc)`, while SQLAlchemy columns are plain `DateTime` and SQLite does not preserve a timezone offset in the stored representation. Some old columns were added by SQLite `ALTER TABLE` patches. Model defaults and actual stored values therefore do not prove a uniform UTC policy.

**PROPOSED:** Store new instants as UTC-aware PostgreSQL `TIMESTAMP WITH TIME ZONE`; serialize RFC 3339 with `Z` or explicit offset; keep calendar dates as `DATE`; keep local transport schedule times with a declared timezone (Lahore/IANA zone) or explicit local-time plus zone model. For historical values, classify each column and source: treat as UTC only when verified, otherwise preserve the wall-clock value with provenance until a migration decision is approved. Do not apply a blind offset conversion.

## 8. Priority order

1. Preserve and checksum an encrypted source backup; rerun validation on a fresh copy immediately before cutover.
2. Rehearse Alembic baseline adoption and vehicle uniqueness on a copy; keep the original DB untouched until approval and rollback plan are concrete.
3. Test actual PostgreSQL transaction lock behavior, pool mode and race test against a disposable PostgreSQL/Supabase database.
4. Resolve database-controlled first-admin bootstrap before enabling PostgreSQL registration in production.
5. Define a future service-run/date and segment occupancy model before treating current route-wide booking counts as a complete reservation guarantee.
6. Review tenant/guardian/driver/booking consistency queries and introduce constraints only after all violating records are accounted for.
7. Set timestamp, GPS retention/indexing, backup, restore and RPO/RTO policy before a pilot.
