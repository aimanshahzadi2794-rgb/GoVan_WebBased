# GoVan Phase 0 — Marketplace Architecture Summary

## Purpose and baseline

This is a documentation-only, backward-compatible design against SRS v2.2 and stable commit 801c40d99484b451f3c25e4aa0f77178980d5d9e. Proposed policies remain unapproved until supervisor/pilot confirmation. No implementation, schema, test, database, or Git history change is included.

The SRS v2.2 audit is preserved at docs/SRS_V2_2_IMPLEMENTATION_AUDIT/. Its earlier statement about a detached partner checkout described a separate Codex worktree. This project checkout is govan-development and exactly matches origin/govan-development at 801c40d. The integrated source, not the detached worktree, is the design baseline.

## Recommended architecture

Keep existing User identity, authentication, organization tenant, organization onboarding, OrganizationMemberRequest, Route, Trip, Booking and GuardianLink contracts. Add a marketplace/driver domain in parallel:

1. One User and one DriverProfile per driver. A driver may own one independent Provider account and accept multiple organization memberships. Email remains the unique login identity.
2. TransportProvider represents either an independent driver provider (owner_user_id) or an organization provider (organization_id), with exactly one owner. Existing Organization remains the enterprise tenant and is not replaced.
3. OrganizationDriverMembership explicitly records invitation, acceptance, status, relationship type, effective period and action/resource permissions. Existing User.organization_id remains a legacy single-tenant compatibility anchor; it is not repurposed as the membership list or authorization source for new flows.
4. Vehicle owner/provider and dated service assignment are modeled separately. Existing Vehicle.organization_id remains compatible while new listings and assignments use explicit links.
5. A verified provider publishes ServiceListing, coverage and schedules. Provider-set fare is authoritative; a configurable distance-based recommendation is advisory.
6. TransportArrangement represents a guardian's requested recurring service period and approval lifecycle. Dated Trip remains the operational run. PassengerManifestEntry and AttendanceEvent represent run-level passenger operations.
7. A shared capacity service/ledger must account for both legacy dated Booking rows and new recurring arrangements for overlapping service/run capacity. New and old endpoints must not maintain independent seat counters.
8. Driver context selection is a UI preference. It grants no authority. Each protected request resolves identity, active membership, effective dates, explicit permission, resource owner and tenant on the server.

## Existing components to reuse

- FastAPI authentication/JWT, Super Admin bootstrap, approval-gated organization applications and token/email utilities: backend/app/auth.py, backend/app/deps.py, backend/app/routers/auth.py and organization_applications.py.
- Tenant-scoped organization entities and APIs: Organization, Vehicle, Route/Stop, Trip/TripLocation, Booking, GuardianLink, Notification and ActivityLog in backend/app/models.py and backend/app/routers/.
- Alembic head f3a7c9d2e610 and linear migration chain. New revisions must continue from this head.
- PWA login, parent/driver pages, route map and APIs; Flutter AuthService/secure token store and role entry; Admin Web OrganizationsTab, UsersTab and dashboard navigation.
- Existing organization member signup and approval remains distinct. New driver memberships require explicit invite acceptance; migration must not treat a legacy account as accepted.

## Proposed additive schema

Introduce DriverProfile, DriverVerificationDocument metadata, TransportProvider, OrganizationDriverMembership and normalized MembershipPermission. Add Vehicle.owner_provider_id and VehicleAssignment history. Add ServiceListing, ServiceCoverage, ServiceSchedule, ServiceListingVehicle/Driver, FareRateConfig, TransportArrangement, ServiceCapacitySlot, PassengerManifestEntry and AttendanceEvent. Link existing Route/Trip/Booking where applicable; do not replace existing dated Booking API.

Use portable integer keys, indexed foreign keys, string states with CHECK constraints, UTC timestamps, nonnegative money/capacity checks, normalized unique constraints, and partial unique indexes only where both SQLite/PostgreSQL support is validated. Store protected document object keys/metadata, not raw documents in public database columns.

## Security rules

- Independent-driver registration is a separate endpoint/state machine; public registration cannot select privileged roles or organization IDs.
- Account email verification and Super Admin provider/driver verification precede listing publication.
- New enterprise access requires an accepted, active, time-valid membership plus permission for the target action/resource. Default deny.
- Do not grant access from User.organization_id alone in new marketplace endpoints, a client-supplied provider ID, selected UI context, or JWT role claim.
- Revocation takes effect on the next authorization check; avoid permission caches without invalidation/versioning.
- Guardians see only their verified linked child and authorized active arrangement/run. Do not expose home coordinates in public discovery.
- No payment gateway is designed in this phase. Fare data is not a payment credential.

## Phase order

Phase 1.1 adds independent identity/profile/email/document verification and Super Admin review. Phase 1.2 adds accepted enterprise membership/context and ownership assignments. Phase 1.3 adds listings, coverage/schedules/capacity/fare. Phase 2 adds parent discovery and recurring arrangements/manifests. Later work connects Flutter operations, GPS, attendance, SOS, AI and evaluation.

## Decisions requiring approval

Confirm policies in 01_PRODUCT_DECISIONS_AND_OPEN_QUESTIONS.md before implementation, especially driver evidence/checklist, provider account model, enterprise permission templates, monthly-vs-configurable service period, cancellation/capacity terms, guardian consent/verification, location retention and named human SOS responsibility.

## Risks

The key compatibility risk is mixing current route/date booking counts with new per-service recurring inventory. A shared reservation service and migration/backfill rehearsal are required before making any existing route discoverable. Another risk is stale authorization if membership or context permissions are cached. SQLite has coarse write locking; concurrency must also be validated on PostgreSQL before production.
