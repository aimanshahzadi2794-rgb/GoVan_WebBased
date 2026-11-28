# GoVan Supabase Integration Assessment

**Audit type:** Read-only repository review; no application or database changes were made.
**Classification:** `CURRENT` means verified in checked-in source, project files, or the existing SQLite database; `PROPOSED` means a recommended future design; `UNKNOWN` means the repository does not establish the fact.
**Date:** 2026-11-25

## Executive recommendation

**PROPOSED — Option B:** Keep FastAPI as the only business API and authorization boundary; retain its current password/JWT identity system for the near term; migrate SQLAlchemy-managed data to managed PostgreSQL with Alembic before relying on it for a pilot. Supabase can provide the PostgreSQL host, but do not expose direct client database access or use Supabase Auth in the same migration step. This minimizes simultaneous changes to identity, authorization, data, and both clients while giving the backend a more suitable concurrent transactional database.

This is conditional on first adding migrations, checking tenant and relationship integrity, fixing booking capacity concurrency, and establishing backups. The existing SQLite foreign-key pragma is off in the audited database connection; PostgreSQL will enforce the declared foreign keys. Existing tenant authorization is implemented in FastAPI but is not a substitute for database RLS if direct Supabase Data API access is ever enabled.

The Flutter app is **not ready for API integration**: it is an incomplete local demo shell, stores user passwords in GetStorage, has no API client or map/GPS dependency, references an asset absent from the supplied folder, and has no Android/iOS project directories. The existing React PWA has useful real API-connected Parent/Guardian and Driver workflows, but is a reference implementation and uses browser-only GPS and an in-memory offline queue.

## 1. Verified repository structure

| Path | CURRENT finding |
|---|---|
| `backend/` | FastAPI modular monolith in `app/`; SQLAlchemy models, router modules, SQLite files `govan.db` and `test_govan.db`, tests, seed script and requirements. No Alembic configuration or migration versions were found. |
| `admin-web/` | React + Vite administrator dashboard. `src/App.jsx` routes to `AdminDashboard`; `src/pages/AdminDashboard.jsx` holds the dashboard UI. API helper calls the shared FastAPI API. |
| `govan-app/` | Separate React + Vite PWA with Passenger, Guardian and Driver workflows and shared API helper. Preserve as workflow reference; it is not the target native mobile client. |
| `govan_dataset/` | Separate OSM-backed road-network and synthetic/simulated data pipeline, reports and documentation. Its README says it does not load data into the application database. Treat all generated user, booking, trip and GPS data as synthetic/simulated; do not use it as evidence of Lahore demand or observed traffic. |
| `docs/` | Existing target architecture/design documents include `WEB_DASHBOARD_ARCHITECTURE.md`, `MOBILE_APP_ARCHITECTURE.md`, AI API/workflow/security documents, and `DESIGN_SYSTEM.md`. Their CURRENT/PROPOSED distinctions and target role boundaries informed this assessment. They were preserved. |
| `GoVan-main/` | Actual Flutter folder spelling observed in the root listing (Windows path matching is case-insensitive, so the requested `GOVAN-MAIN` path resolves to it). Contains `pubspec.yaml`, `README.md`, and `lib/`; no nested project root was found. It has no `android/` or `ios/` directory. |

`GoVan-main/lib/` contains `app/routes`, `app/theme`, `controllers`, `models`, `screens/auth`, `screens/customer`, `screens/owner`, and `widgets`. GetX is used for navigation/state. Registered routes are `/`, `/role`, `/login`, `/signup`, `/owner`, and `/customer`. The live role selector presents Owner and Customer. Customer screens include ride booking, trips, van tracking, routes, notifications, support, owner payment details and profile. Owner screens include routes, vans, customers, trips, earnings and profile. These are legacy concepts; the existing backend has no Owner role/entity and no fares, payments, earnings or Customer role. Owner operations should map to Fleet Manager web only after aligning with organization-scoped backend capabilities. No Driver screen or Driver route is present in Flutter.

The checked Flutter dependency list includes GetX, GetStorage, UI packages and Flutter SDK packages, but no HTTP/Dio client, secure-storage package, map, geolocation, background-location or push-notification plugin. `main.dart` initializes GetStorage and installs local controllers. `AuthController` compares and persists plaintext passwords and user records in GetStorage; `UserModel` includes password in JSON. `TransportController` seeds in-memory owners/routes; other screens use hardcoded sample values and GetStorage records. No API host, HTTP request or backend integration was found in Flutter source. The UI's tracking/notification labels are not proof of device GPS or push APIs.

`pubspec.yaml` declares `assets/images/app_logo.jpeg`, but the root Flutter folder listing contained no `assets/` folder. The logo may therefore be missing from this supplied copy. Android/iOS bundle IDs, permissions, location background modes, signing, and platform build configuration are **UNKNOWN / absent from this folder** and need to be added or recovered before native builds.

## 2. Current architecture and API evidence

### FastAPI and clients

**CURRENT:** `backend/app/main.py` creates SQLAlchemy metadata at startup, runs an SQLite-only schema patch helper, and mounts auth, users, organizations, vehicles, drivers, routes, trips, bookings, alerts, notifications, maintenance, geocode, demo, reports and audit routers. The business API is a shared FastAPI backend and defaults to a file-backed SQLite database. There is no Supabase SDK, Supabase URL/key configuration, Alembic, or Supabase Auth validation in the inspected source.

**CURRENT:** `admin-web` and `govan-app` each store the access token in browser `localStorage` as `govan_token` and add it as a Bearer token. Both use the same configurable API base URL. The web dashboard allows `admin`, `super_admin`, `organization_admin` and `fleet_manager`; it caches user JSON locally and uses API permissions for actual reads/writes. UI checks alone are not authorization.

**CURRENT:** The PWA makes requests for current routes, bookings, trips, guardian passenger list, trip start/end/location/stops, SOS, notifications and profile. The Driver dashboard requests browser geolocation about every seven seconds and queues failed/offline GPS points in memory only. The app shell has offline behavior; this is not durable offline synchronization or native background tracking. Notifications are in-app API polling, not FCM/APNs delivery. There is no current device-token registration API.

### Existing architecture documentation comparison

The existing `MOBILE_APP_ARCHITECTURE.md` describes `GoVan-main/` as the Flutter starting point and explicitly marks its Customer/Owner paths as local demo workflows; it calls for adapting Customer toward Parent/Guardian, moving Owner work to Fleet Manager web, and building Driver flows. The repository confirms these boundaries, and the audit adds that Android/iOS directories and the declared image asset are absent in the supplied folder.

The existing `WEB_DASHBOARD_ARCHITECTURE.md` correctly identifies `admin-web/` as the final Fleet Manager/Super Admin surface and `govan-app/` as the reference PWA. It also records important API gaps: no guardian booking proxy, no booking approval/reservation state machine, no attendance manifest/event API, no device push token API, and no production AI router. This audit agrees. The docs' target architecture must not be read as evidence these proposed APIs already exist.

## 3. Existing schema and database audit

See also [SUPABASE_DATABASE_MIGRATION_PLAN.md](./SUPABASE_DATABASE_MIGRATION_PLAN.md) for the table inventory and sequence.

**CURRENT:** SQLAlchemy models define 15 tables: `organizations`, `users`, `password_reset_tokens`, `guardian_links`, `vehicles`, `routes`, `stops`, `trips`, `trip_locations`, `trip_stop_events`, `bookings`, `emergency_alerts`, `notifications`, `maintenance_records`, and `activity_logs`. Fields and relationships are described in the migration plan. IDs are integer primary keys. Coordinates are float pairs. Route `days_of_week` and audit `details` use SQLAlchemy `JSON`; timestamps use timezone-aware Python defaults but columns are plain SQLAlchemy `DateTime` without explicit timezone configuration. Several status and category fields are free-form strings.

**CURRENT:** Unique constraints/indexes include user email, vehicle plate number, password reset token hash, guardian/passenger pair, and notification event key. Explicit FKs cover the model relationships. Organization FKs on users, vehicles and routes are nullable with `ON DELETE SET NULL`; guardian links cascade on user deletion; notification user cascades; several trip/route/booking/history references use the database's default delete behavior. Relationship cascades are also configured for selected ORM child collections.

**CURRENT:** The SQLite connection uses `check_same_thread=False`; `SessionLocal` is synchronous. `database.py` contains SQLite `PRAGMA table_info`, `ALTER TABLE`, `CREATE INDEX IF NOT EXISTS`, and SQLite-specific `BEGIN IMMEDIATE` in first-admin registration. `main.py` uses `Base.metadata.create_all()` plus ad-hoc SQLite patching, not versioned migrations. The source comment claiming a one-line PostgreSQL switch is incomplete as an operational migration strategy.

The existing `backend/govan.db` was inspected read-only. It contains the expected 15 tables and indexes; `PRAGMA foreign_key_check` returned no rows for the current data. `PRAGMA foreign_keys` on the inspected SQLite connection returned `0`, and source setup does not register a SQLite connect event to enable it. SQLite foreign-key declarations therefore are not reliably enforced for that connection. Confirm per-connection behavior during any data validation; don't interpret an empty current violation report as enforcement.

**CURRENT gaps / risks:**

- Booking capacity is counted against all confirmed bookings on a route. There is no run/service-date reservation key or segment occupancy. `create_booking()` checks count and inserts in separate operations without a lock or database-enforced capacity invariant. Concurrent requests can overbook; production PostgreSQL alone does not fix this without transaction/locking design.
- No database constraints enforce `capacity > 0`, valid status enums, route stop sequence uniqueness, booking passenger/route organization consistency, passenger/guardian role correctness in a link, driver/route organization consistency, trip status transitions, or boarding-before-dropoff beyond application checks.
- Several FK columns used in list/join filters have no explicit indexes in model declarations (e.g., route/trip/booking/alert/maintenance relationship columns); only declared `index=True`, primary/unique indexes and observed DB indexes exist. Design composite indexes from actual tenant/query patterns after query review.
- Nullable organization IDs permit platform-wide or unassigned records and require consistent handling. Tenant integrity is mostly application-enforced; there is no composite tenant FK or RLS today.
- `Float` is appropriate for current coordinate storage but avoid binary floats for future currency values; use fixed-precision numeric for money. No payment model exists now.
- PostgreSQL enum creation/migration, JSON type/operator behavior, sequence/identity preservation, timezone normalization, null ordering/collation and constraint validation require explicit migration decisions. No SQLite-specific query usage was found beyond initialization and first-admin locking, but that does not establish behavioral parity.

## 4. Authentication and RBAC findings

**CURRENT:** Passwords are bcrypt-hashed server-side with Passlib. Access tokens are JWTs signed HS256 with `GOVAN_SECRET_KEY`, `sub` as integer user ID, `role`, and an eight-hour expiry. `get_current_user()` decodes the JWT and reloads the current user from DB; it checks active user and organization status. It does not trust the JWT role alone. No refresh token, revocation list, `jti`, MFA, or session inventory is present.

**CURRENT:** `/auth/register` allows passenger, driver, guardian, and first platform admin roles; manager roles are excluded from public schema and assigned through admin user management. Organization assignment from public registration is rejected. `/auth/login` authenticates email/password and rejects inactive/suspended accounts. `/auth/me` returns the current account. Password reset stores only a SHA-256 token hash and expires after 30 minutes; repository code has no email delivery provider, so reset-link delivery is **not implemented/UNKNOWN operationally** despite the endpoint. Password reset does not visibly revoke existing access tokens; because tokens are stateless and no token version is checked, they may remain usable until expiry.

Roles in SQLAlchemy are `super_admin`, legacy `admin`, `organization_admin`, `fleet_manager`, `driver`, `passenger`, and `guardian`. `admin` and `super_admin` both get platform-wide access in helper functions. `organization_admin` and `fleet_manager` share manager dependencies in many endpoints. Organization scope is applied with helper filters and direct ownership checks. Guardian passenger listing and active-trip lookup verify GuardianLink and organization; booking creation/cancel is passenger-only. Drivers are checked against `Trip.driver_id` for trip actions. Manager assignment of users/vehicles/routes/trips is backend-gated, and trip creation checks driver and route organization.

Security caveats: the API depends on disciplined per-route checks; this is not DB-level isolation. Some internal/derived relations require tests and query audit whenever APIs are added. Public registration can create a driver or guardian with no organization (and cannot self-assign one); an approved invitation/provisioning lifecycle is still needed. In-memory/demo Flutter's role selector is not authoritative. React browser localStorage bearer tokens are readable to injected same-origin JavaScript; use hardened XSS controls and consider a BFF/secure cookie design for the web client. Production `GOVAN_SECRET_KEY` is required by code, but `.env.example` is only a placeholder and must never be used as a real secret.

## 5. Supabase/PostgreSQL suitability and free plan

**CURRENT:** Neither React app calls Supabase; the Flutter app has no network/auth integration. FastAPI is the only existing data and authorization service. Current Realtime is implemented through REST polling, not Supabase Realtime.

**PROPOSED:** Supabase PostgreSQL is compatible with the SQLAlchemy model direction after managed Alembic migrations and a conversion runbook. Treat a Supabase project as managed Postgres in this Option B design. Keep the database unreachable from public clients where possible, use a backend-only database connection/pooler, and keep service-role or privileged database credentials in server-side secret management. The Supabase anon/publishable key is not a database password, but direct client use would require carefully designed and tested RLS.

**UNKNOWN:** Current free plan suitability for this project's real GPS volume cannot be proven from the repository. GPS rows are retained without a retention/partition policy; volume depends on fleet size, reporting interval, active hours and indexes. A 7-second feed could grow materially and use Realtime egress if broadcast naively. Measure a pilot workload before selecting a plan.

As checked on 2026-11-25 against Supabase's official pricing/docs: Free lists 500 MB database quota, 5 GB egress, 5 GB cached egress, 1 GB file storage, 50,000 MAU and 2 million Realtime messages, with a 200 concurrent connection limit; Free projects may pause after a week of low activity. Free has no automatic backups/PITR; Supabase recommends regular off-site exports. Pricing and quota terms change, so re-check before a pilot. See [Supabase pricing](https://supabase.com/pricing), [Realtime limits](https://supabase.com/docs/guides/realtime/limits), [project pausing](https://supabase.com/docs/guides/platform/free-project-pausing), and [database backups](https://supabase.com/docs/guides/platform/backups).

**Assessment:** Free is reasonable for local development, coursework and an explicitly non-critical demo if the 500 MB quota/activity pause behavior, no managed backup guarantee, low connection capacity and data-export plan are accepted. It is not a dependable service tier for a live Lahore pilot involving children's locations or operations that users rely on. Use a paid plan or another tier with documented recovery, no inactivity pause and adequate measured capacity before pilot. Current pricing source lists Pro from $25/month and daily backups retained seven days; exact invoice depends on current configuration/usage and must be rechecked at procurement time.

## 6. Architecture option comparison

| Criterion | A. FastAPI + SQLite + current auth | B. FastAPI + Supabase Postgres + current auth | C. FastAPI + Supabase Auth + Supabase Postgres |
|---|---|---|---|
| Security | Existing backend controls; single-file DB and SQLite connection/FK configuration limit robustness. | Retains one authorization authority in FastAPI; managed Postgres constraints/RLS can add defense in depth. | Requires secure Supabase JWT validation plus a second role/tenant authorization map; direct client access makes RLS policy correctness critical. |
| Complexity | Lowest immediate work; current clients already use API. | Moderate schema migration, Alembic, pooling, operational and data validation work. | Highest: database and identity migration plus cross-client session changes, JWT claim design, role/tenant mapping and RLS. |
| Migration risk | None now. | Medium/high; existing data and SQLite behavior must be preserved. | High; data and accounts/passwords/sessions change together. |
| Mobile integration | Flutter must still add API/auth/storage; no existing integration. | Same HTTP API as current clients; no new Supabase mobile SDK required. | SDK can provide auth session, but Flutter still needs the FastAPI business API and token exchange/validation agreement. |
| React integration | Current API helpers are reusable. | Current API helpers are reusable with same JWT contract. | Login/session lifecycle and token source change; web auth storage design needs review. |
| Scalability / concurrency | Good for local single-user demo, poor fit for concurrent pilot writes and durable cloud operation. | Better managed relational concurrency; still needs capacity transaction fixes, indexes, GPS retention and pooling. | Same DB benefits as B; Auth features add convenience but do not solve workload/data design by themselves. |
| Maintenance | Low initially, higher as operational needs exceed embedded DB. | Moderate; one FastAPI auth/business stack and managed Postgres. | Higher integration burden and split ownership between Supabase Auth, FastAPI and RLS. |
| Pilot readiness | Not recommended for real multi-user pilot. | Best of these three after the listed migration/security gates. | Possible later if there is a concrete product need for hosted auth and integration work is budgeted. |

**Recommendation: Option B**, phased: first migrate safely with Alembic while preserving current clients and auth. Consider Option C later only if its hosted Auth lifecycle is valuable enough to justify controlled identity migration and token/RLS complexity. Do not pick it solely to use Supabase. If near-term demand is only a local university demonstration, Option A remains the simplest short-lived baseline, but it does not meet the shared authoritative pilot database objective.

## 7. Decision gates and critical risks

1. **Schema/migrations:** create a baseline migration from current actual schema; reconcile live `govan.db`, ORM metadata and historical patch logic before applying to any production database.
2. **Integrity/tenancy:** audit orphan relationships and organization mismatches; enable FK enforcement in all SQLite validation connections; design tenant consistency constraints and indexes.
3. **Concurrency:** specify service-run/date reservation semantics and atomically reserve capacity with a transaction and row/advisory lock or equivalent; add idempotency for retried bookings and GPS batches.
4. **Authentication:** choose user-ID mapping, reset email delivery and session invalidation policy. Keep the current JWT signer secret separate from Supabase DB credentials. Do not assume HS256 tokens match Supabase signing/claims.
5. **Privacy and GPS:** define purpose, consent, precision, transport security, access logs, retention/deletion, incident response, and data export. Restrict trip history to authorized organization users and assigned trip audiences.
6. **Operations:** establish off-site backups and restore drills, usage monitoring, pool sizing, staging/prod separation, and a rollback/cutover plan before pilot.
7. **Flutter readiness:** provision/recover Android/iOS project files and asset, replace local account/password store, implement role-driven API flows, and port/adapt PWA workflows only after backend contracts are settled.

## Scope confirmation

This audit created only the three Markdown assessment files in `docs/`. No application source, Flutter/React/FastAPI file, SQLite database, dependency/package file, environment file, or project directory was modified. No migration, dependency installation, or application test was run.
