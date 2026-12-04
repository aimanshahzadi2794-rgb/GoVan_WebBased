# Backend and Database Audit

## Backend shape and strongest implemented paths

FastAPI mounts auth, vehicles, drivers, routes, trips, dated bookings, alerts, notifications, organizations, organization applications, reports, audit, schools, geocoding and an explicit demo center (`backend/app/main.py`). SQLAlchemy models include User, Organization, OrganizationApplication and hashed action tokens, OrganizationMemberRequest, GuardianLink, Vehicle, Route/Stop, Trip/TripLocation/TripStopEvent, Booking, StudentTransportProfile, EmergencyAlert, Notification and ActivityLog.

The strongest vertical is organization onboarding: application submission → email verification/resend/status token → Super Admin approval/rejection → Fleet Manager provisioning and single-use activation. `backend/app/routers/organization_applications.py` implements the lifecycle; `backend/tests/test_application_verification_and_provisioning.py` and `test_organization_applications.py` cover token privacy, resend, review and activation. Approval requires verified applicant email. Tests capture email in a controlled outbox; this does not verify real SMTP delivery.

Operational APIs support scoped organizations, vehicles, drivers, routes/stops, dated trips and booking requests/decisions, trip locations, stop-reached events, guardian passenger listing, in-app notifications, SOS resolution, reports and audit logs. The prior integration report records 120 backend passes; the suite was not rerun for this audit.

## Material SRS gaps

- No normalized provider/independent-driver profile and verification lifecycle, driver-owned vehicle owner/client assignment model, organization-driver membership, explicit permissions/effective dates, or independent/enterprise context switch (`backend/app/models.py`).
- No service listing, recurring schedule/inventory, recurring transport arrangement, search/filter/ranking, fare recommendation or provider discovery API. `Booking.service_date` is a dated request, not the SRS recurring arrangement/derived-run model. Legacy `POST /bookings/` is deprecated.
- No per-passenger attendance model/API. `TripStopEvent` records a stop reached event, not boarding/drop-off by assigned manifest passenger.
- No real push/SMS delivery, complaint workflow, listing report, payment status, retention enforcement or route-deviation detector.
- Reports provide operational aggregates; SRS metric definitions and verified ETA/error/conversion evidence are incomplete.

## Schema and migration review

Alembic is reported as a linear graph ending at `f3a7c9d2e610`; this revision declares `down_revision = a82f9c614d30` and creates organization member request rows, status/role checks, foreign keys, and a partial unique index on pending lowercase email. `a82f9c614d30` descends from `3c91d7e42a6b` and adds onboarding token/workflow tables. Prior integration validation reported one head at `f3a7c9d2e610`, schema consistency and disposable-database migration success; a fresh migration run was not performed here.

`backend/app/database.py::ensure_sqlite_schema` still contains legacy SQLite-only ad-hoc column additions alongside Alembic as schema source of truth. Keep future changes migration-managed; validate clean install and existing DB upgrades separately. SQLite evidence does not establish PostgreSQL index/locking/concurrency parity. Managed PostgreSQL remains planned rather than deployment-verified.

## Data and integrity findings

- Organization-scoped user/route access and guardian links exist; explicit provider owner/serving-client relationships do not.
- Dated booking capacity and concurrency checks exist; recurring-period reservation and recurring manifest derivation do not.
- Vehicle capacity exists, but enforcement that service capacity is no greater than verified safe/legal seating capacity is not established.
- Trip GPS rows include capture times; retention and deletion for child locations are undecided.
- Synthetic data and tenant-scoped demo reset exist. Keep demo data isolated from actual organizations.

## Data protection

The original SQLite database was not opened or changed. Prior migration validation is inherited evidence, not a new run. No table counts, credentials or personal data are included here.
