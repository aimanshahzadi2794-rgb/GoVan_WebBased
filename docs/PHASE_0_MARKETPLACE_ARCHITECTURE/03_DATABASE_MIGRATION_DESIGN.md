# Database and Migration Design

## Current relevant schema

Stable code models User (unique email, one role, optional organization_id/vehicle_id), Organization (tenant/provider-like types), OrganizationMemberRequest, Vehicle (ownership_type plus organization_id), Route/Stop, Trip/TripLocation/TripStopEvent, Booking (service_date, route, passenger and trip), GuardianLink, OrganizationServiceArea, notification/alert and audit rows. There is no driver membership, listing, recurring arrangement, manifest-entry or per-passenger attendance table.

Alembic currently has a single linear history ending at f3a7c9d2e610. The integrated validation report records one head at that revision. Continue with one child revision at a time; do not branch from an older baseline.

## Additive revision plan

| Revision purpose | Additive changes | Data treatment / gate |
|---|---|---|
| 1.1 Driver identity profile | Create driver_profiles and driver_verification_documents; driver_profile.user_id PK/FK users.id; unique document reference; status checks and review indexes. Add no required User columns unless nullable. | Create profile only at registration; no legacy drivers are auto-verified. Do not invent documents or backfill verification. |
| 1.1 provider verification | Create transport_providers; nullable unique owner_user_id and organization_id; CHECK exactly one owner; provider type/status checks; index status+created_at. | Existing organizations are linked only after explicit Super Admin/provider review. No silent auto-publication. |
| 1.2 memberships | Create organization_driver_memberships and membership_permissions; unique org+driver current membership; status, relationship, effective-date checks; indexes by driver/status and organization/status. | Do not create accepted memberships from User.organization_id. Existing accounts retain current legacy semantics. Any invite backfill must be pending acceptance and opt-in. |
| 1.2 ownership/assignments | Add nullable vehicles.owner_provider_id; create vehicle_assignments and driver_assignments with effective periods and status; index resource+period. | Leave ownership unknown where source data is ambiguous. Existing organization_id remains intact. Do not reassign vehicles automatically. |
| 1.3 listings/schedules | Create service_listings, service_coverages, service_schedules, listing-vehicle/driver association tables, fare_rate_configs. Add nullable route/trip links only after compatible migration. | Listings start draft/pending; no existing route is automatically published. Review each listing and capacity before activation. |
| 1.3 shared capacity | Create service_capacity_slots unique by listing/schedule/date with capacity/reserved_count/version and indexes. Add nullable references for legacy compatibility only if needed. | Backfill future eligible confirmed dated bookings only for routes explicitly linked to listings. Compare old counts to ledger before enablement; fail closed on mismatch. |
| 2.1 arrangement lifecycle | Create transport_arrangements with guardian/passenger/listing, requested/approved dates, fare snapshot and state checks; unique idempotency key; audit actor/time. | Existing Booking rows remain unchanged. No implicit conversion. |
| 2.2 manifest/attendance | Create passenger_manifest_entries and attendance_events, unique trip+arrangement/passenger; event type checks; indexes trip/status/passenger. Add nullable Trip listing/schedule/assignment FKs if not done. | Generate manifests only for active arrangements and appropriate run dates; preserve historical trips and existing Booking relationships. |

Migration IDs/names are illustrative. At implementation, generate each revision from current f3a7c9d2e610 and verify there remains one head. Do not include multiple conceptual releases in one irreversible migration.

## Keys, constraints and indexes

- Keep integer primary keys and SQLAlchemy foreign keys to existing users/organizations/vehicles/routes/trips. Use ondelete RESTRICT for referenced business history unless a deliberate retention policy says otherwise; avoid cascades from user/org deletion into trip/audit history.
- CHECK provider_type, provider status, membership status/relationship, permission action/resource, listing state, fare_basis, arrangement state and attendance type. Validate transitions in domain service/API as well as row values.
- CHECK exactly one provider owner (user OR organization). CHECK effective_to is null or greater than effective_from. CHECK fare and capacity are nonnegative; reserved_count is between 0 and capacity.
- UNIQUE driver_profile.user_id, provider owner_user_id, provider organization_id, (organization_id, driver_user_id) for the active lifecycle, (listing_id, schedule_id, run_date), (trip_id, arrangement_id/passenger_id), and idempotency key per actor/endpoint.
- Index provider status/verification, membership by driver+status and organization+status, permission lookup by membership/resource/action, vehicle assignment resource+effective period, listing public state+provider, schedule listing+dates, slots by listing/date, arrangement guardian/status and provider/status, manifests trip+status, attendance manifest+created_at.
- Partial unique indexes are suitable only when identical predicates are validated on supported SQLite and PostgreSQL versions. Prefer durable lifecycle rows plus transactional uniqueness when portability is uncertain.
- Use Decimal/Numeric for fare amounts, fixed currency code, explicit fare basis and period; do not use binary float for money. Coordinate/geometry precision and region config need approval.

## Lifecycle rules

Provider: draft → pending_verification → verified; reject/suspend/reinstate require actor/time/reason and audit. Driver email verification is a separate signal from driver-document/provider verification. Membership: invited → active only after acceptance and effective start; active → suspended/revoked/expired; terminal state cannot regain access without a new reviewed lifecycle. Listing: draft → pending_review → active only when provider/driver/vehicle eligibility passes; active ↔ paused; closed/rejected is non-bookable. Arrangement: pending → confirmed/rejected/cancelled; confirmed → cancelled/completed/expired. Corrections are audited, not silent state rewrites.

## Concurrency strategy

### Recurring seat reservation

Materialize one ServiceCapacitySlot for every listing schedule/run date. In one DB transaction: resolve all affected dates; lock slot rows in stable date/id order; re-read capacity and reserved count; include qualifying legacy dated Booking reservations on that same run; reject if any slot would exceed capacity; increment counters and insert arrangement/reservation atomically. Release only future, policy-eligible reservations on cancellation. Keep idempotency key to prevent retries duplicating reservations.

PostgreSQL: SELECT ... FOR UPDATE on slot rows under READ COMMITTED, unique constraints, update with capacity guard, retry bounded serialization/deadlock conflicts. SQLite: acquire write serialization with BEGIN IMMEDIATE, use short transactions and the same unique/conditional updates; do not assume SQLite lock behavior proves PostgreSQL concurrency. Capacity conflict returns 409.

### Driver/vehicle collision prevention

Lock stable resource rows for driver and vehicle in sorted order in the assignment transaction, query overlapping active effective periods, then insert assignment. PostgreSQL row/advisory locks and SQLite BEGIN IMMEDIATE are distinct implementations behind one service. Range overlap cannot be enforced portably with a simple unique index. Test simultaneous requests for both resource types. Membership revocation and assignment changes must re-check permissions inside the transaction.

## SQLite/PostgreSQL considerations

- Existing backend maps postgres URLs to psycopg. Use SQLAlchemy portable types; avoid DB-native enums unless there is a migration plan for both DBs.
- SQLite and PostgreSQL JSON behavior, partial indexes, FK enforcement, timestamps/time zones, case folding, transaction isolation, `FOR UPDATE` and DDL rollback differ. Test on both; SQLite tests alone do not validate production semantics.
- Store times as UTC and serialize with timezone. SQLite naive storage should follow the existing UTC convention consistently; comparisons must normalize.
- Avoid PostGIS-only schema for local MVP. Keep spatial search behind a service abstraction and add PostGIS only with deployment approval.
- Preserve foreign-key enforcement for SQLite; do not use create_all as a production migration substitute.

## Backward compatibility and existing data preservation

1. Expand first: add nullable tables/columns, keep old fields/endpoints/responses and existing authorization untouched.
2. Deploy code that can read old and new representations, but does not publish new listings until capacity reconciliation passes.
3. Treat existing User.organization_id and Vehicle.organization_id as legacy scope/assignment, not proof of accepted membership or ownership.
4. Backfill only deterministic mappings. Unknown provider ownership remains unknown; old driver rows remain legacy-scoped; no user/account role changes.
5. For routes adopted as listings, snapshot eligible future Booking occupancy into ServiceCapacitySlot and compare by route/run/date. Resolve discrepancies before feature activation. Do not reseed/rewrite historical records.
6. Add compatibility adapters so existing dated booking request and response contract still works; adapter and new arrangement call the same inventory service for overlapping capacity.
7. Contract/deprecate fields only in a separately approved later migration after telemetry and rollback window.

## Validation and recovery plan (not executed)

- Take a fresh, verified, consistent backup of a disposable DB; never point the design validation command at the original local or production DB.
- Verify current Alembic version and one head, upgrade disposable copies from both clean install and current f3a7c9d2e610, compare table/row counts and preserve users, orgs, vehicles, routes, trips, bookings, guardian links and audit rows.
- Run schema-vs-model checks, FK/check/index inspection, existing migration tests, data-preservation queries, duplicate membership/provider tests, concurrent booking and assignment races on SQLite and PostgreSQL.
- Rehearse application rollback only before writes to new tables. Once new service arrangements are created, prefer a forward repair; downgrade that drops new data is not safe recovery.
- Capture backup location/integrity, revision, pre/post counts, migration log and reconciliation report. Stop on unexplained count deltas or multiple heads.

No migration was created or executed in this Phase 0 design task.
