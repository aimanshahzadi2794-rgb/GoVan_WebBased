# Domain Model and Proposed ERD

## Existing baseline to preserve

backend/app/models.py currently has:

- User with unique email, single role, optional organization_id and optional vehicle_id.
- Organization as tenant with school/university/company/fleet_owner types.
- OrganizationMemberRequest with one organization_id, role and pending/approved/rejected status; approval creates an account.
- Vehicle with ownership_type (internal/external), organization_id, capacity and driver_user relationship.
- Route and Stop with organization_id/vehicle_id, ordered stops, weekday/window fields.
- Trip with route, driver, service_date/status and location history.
- Booking with passenger/route, stop choices, service_date, status and optional trip association.
- GuardianLink, Notification, EmergencyAlert and ActivityLog.

These entities do not yet constitute a provider marketplace. Avoid changing User.organization_id semantics or rewriting existing Booking rows.

## Proposed entities

### Identity, provider and membership

**DriverProfile** — one-to-one User (user_id PK/FK); minimal driver profile and verification state. Account email/password stay on User.

**DriverVerificationDocument** — driver_profile_id FK; type, protected object key, content digest, uploaded_at, expires_at, review status, reviewed_by_id, reviewed_at and non-sensitive reason code. Do not expose document bytes/object keys in general API responses.

**TransportProvider** — provider_id; provider_type (independent_driver, organization); nullable owner_user_id UNIQUE; nullable organization_id UNIQUE; public profile fields; lifecycle and verification state; verified_at/by. CHECK exactly one owner_user_id or organization_id is set. Independent provider points to one driver User; organization provider points to existing Organization. This avoids duplicate users/organizations.

**OrganizationDriverMembership** — membership_id; organization_id; driver_user_id; relationship_type (affiliated, managed); status (invited, active, suspended, revoked, expired); invited_by_user_id; created_at, accepted_at, effective_from/to, revoked_at/by and authorization_version. Keep historical memberships; enforce at most one active membership per organization/driver with a partial unique index where supported or transactional lifecycle constraint.

**MembershipPermission** — membership_id; resource_type; action; optional resource_id/provider_id; granted_by and effective dates. UNIQUE over membership + scope + action + effective version. No row means deny.

### Vehicle ownership and use

Add nullable Vehicle.owner_provider_id FK while retaining current organization_id for compatibility. **VehicleAssignment** records vehicle_id, organization_id, optional provider_id, assigned_by, status and effective_from/to. Assignment does not transfer ownership. **DriverAssignment** records driver_user_id, organization/provider/listing/trip scope, effective times and status; trip creation checks it.

For existing deployments, Vehicle.organization_id is not proof of legal ownership. Backfill owner_provider_id only when verified; leave unknown owner NULL and preserve legacy tenant assignment.

### Listings, service and fares

**ServiceListing** — provider_id; optional destination/school organization; status (draft, pending_review, active, paused, rejected, closed); fare_amount, currency_code, fare_basis, terms, created/updated and reviewer data. Only an active verified provider and eligible verified driver/vehicle may be discoverable.

**ServiceCoverage** — listing_id; kind (pickup, destination); generalized area label and optional supported geometry. Public API returns coverage, not student home coordinates. Spatial representation is an approval/deployment decision; avoid requiring PostGIS for local SQLite development.

**ServiceSchedule** — listing_id; weekdays; pickup/drop window; effective_from/to; timezone; active. Prefer normalized schedule rules over opaque client recurrence strings.

**ServiceListingVehicle** and **ServiceListingDriver** — many-to-many eligibility links. Every scheduled run validates independent ownership or current accepted enterprise membership and assignment.

**FareRateConfig** — region/currency, base amount, per-km rate, effective period, enabled and audit actor. **FareRecommendation** may be transient or a persisted quote snapshot with distance, rate version, currency, amount and basis. Provider's final listed fare remains distinct and authoritative.

### Recurring arrangements and operations

**TransportArrangement** — guardian_id, passenger_id, listing_id, pickup/drop selection, requested period, recurrence days, requested schedule/window, quoted and agreed fare snapshots, state, actor/timestamps, cancellation reason/time and policy snapshot. State graph: pending → confirmed/rejected/cancelled; confirmed → cancelled/completed/expired. Guardian needs active verified GuardianLink; only authorized provider manager can decide.

**ServiceCapacitySlot** — listing_id + schedule_id + run_date unique; capacity, reserved_count, version. Materialize eligible service dates. A recurring request reserves every applicable slot in its requested range atomically. Approved cutoff rules govern release of future slots on cancellation.

**Trip** remains the dated run. Add nullable service_listing_id/schedule_id/vehicle_assignment_id links; keep route_id, driver_id and existing service_date. **PassengerManifestEntry** connects Trip to passenger/arrangement with pickup/drop stops and lifecycle. **AttendanceEvent** records manifest_entry_id, event_type (boarded/dropped_off), actor, timestamp and source; reject arbitrary passenger IDs outside the trip manifest.

Existing Booking remains the dated legacy contract. For a route linked to a marketplace listing, old and new endpoints reserve the same ServiceCapacitySlot. Do not silently convert old bookings to recurring agreements.

## Mermaid ER diagram

~~~mermaid
erDiagram
    USER ||--o| DRIVER_PROFILE : has
    USER ||--o| TRANSPORT_PROVIDER : owns_independent
    ORGANIZATION ||--o| TRANSPORT_PROVIDER : operates
    DRIVER_PROFILE ||--o{ DRIVER_VERIFICATION_DOCUMENT : submits
    USER ||--o{ ORGANIZATION_DRIVER_MEMBERSHIP : accepts
    ORGANIZATION ||--o{ ORGANIZATION_DRIVER_MEMBERSHIP : grants
    ORGANIZATION_DRIVER_MEMBERSHIP ||--o{ MEMBERSHIP_PERMISSION : scopes
    TRANSPORT_PROVIDER ||--o{ SERVICE_LISTING : publishes
    TRANSPORT_PROVIDER ||--o{ VEHICLE : owns
    VEHICLE ||--o{ VEHICLE_ASSIGNMENT : assigned_through
    ORGANIZATION ||--o{ VEHICLE_ASSIGNMENT : receives
    SERVICE_LISTING ||--o{ SERVICE_COVERAGE : covers
    SERVICE_LISTING ||--o{ SERVICE_SCHEDULE : schedules
    SERVICE_LISTING ||--o{ SERVICE_LISTING_VEHICLE : uses
    VEHICLE ||--o{ SERVICE_LISTING_VEHICLE : eligible_for
    SERVICE_LISTING ||--o{ SERVICE_LISTING_DRIVER : uses
    USER ||--o{ SERVICE_LISTING_DRIVER : eligible_driver
    SERVICE_SCHEDULE ||--o{ SERVICE_CAPACITY_SLOT : creates
    SERVICE_LISTING ||--o{ TRANSPORT_ARRANGEMENT : requested_for
    USER ||--o{ TRANSPORT_ARRANGEMENT : guardian
    USER ||--o{ TRANSPORT_ARRANGEMENT : passenger
    ROUTE ||--o{ TRIP : legacy_route
    SERVICE_LISTING ||--o{ TRIP : marketplace_run
    TRIP ||--o{ PASSENGER_MANIFEST_ENTRY : manifests
    TRANSPORT_ARRANGEMENT ||--o{ PASSENGER_MANIFEST_ENTRY : generates
    PASSENGER_MANIFEST_ENTRY ||--o{ ATTENDANCE_EVENT : records
    USER ||--o{ GUARDIAN_LINK : guardian_or_child
    ROUTE ||--o{ BOOKING : legacy_contract
    USER ||--o{ BOOKING : passenger
~~~

## Authorization ownership rules

TransportProvider owns listings and verification. Organization remains the enterprise tenant. Vehicle.owner_provider_id answers who owns it; VehicleAssignment answers who may use/manage it and when; Trip/DriverAssignment answers who is assigned to a run. Membership grants only explicit action/resource scope. Provider/org/context IDs from clients are selectors, never proof of permission.

## Open design dependencies

Approve whether a school may publish as provider, which driver documents are required, public coverage precision, service period/calendar, fare currency/basis, manager-vs-driver membership initiation and how legacy bookings share inventory. See 01_PRODUCT_DECISIONS_AND_OPEN_QUESTIONS.md.
