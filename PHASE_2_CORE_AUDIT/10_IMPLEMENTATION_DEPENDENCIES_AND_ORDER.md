# Implementation Dependencies and Recommended Order

## Part 1 — Onboarding and production foundation

**Scope:** organization application and approval, manager provisioning, production environment config, login/session validation, reset email, staging verification.

**Dependencies/order:**

1. Agree application fields, required organization verification evidence, review authority, rejection/resubmission rules, and status lifecycle.
2. Extend existing organization domain/API and database through Alembic; define permitted creator/reviewer roles and audit events before UI work.
3. Implement public website intake against that API and admin review UI; only approved organizations receive scoped manager accounts.
4. Configure HTTPS API/admin/site origins and CORS for dev/stage/prod; set Flutter `API_BASE_URL` per build profile.
5. Add mail provider/secrets and reset delivery using the existing hashed expiring token flow.
6. Revalidate `/auth/me` on web app startup and standardize expiry/logout behavior.
7. Validate in staging using browser direct refresh and mobile account flows; never use production credentials in tests.

**Blockers/risks:** organization approval semantics and deployment URLs/provider credentials need product/operator decisions. Website CTA destination should change only after the public application route exists.

## Part 2 — Flutter core transport operations

**Scope:** connect role dashboards to existing backend for passengers, guardians, and drivers.

**Dependencies/order:**

1. Freeze API payload/role contracts (passenger ↔ student UI, booking service date/stops, guardian linking, driver assignment).
2. Build typed Flutter repository/service layer over existing API client, with explicit loading, empty, error, and offline states.
3. Implement student/guardian reads and booking request/cancel; use the newer `/bookings/requests` lifecycle and backend authorization.
4. Implement driver assignments, start/end, location queue/acknowledgement, stop events, and profile update.
5. Implement notifications and SOS against backend endpoints; do not show local-only mutation as persisted success.
6. Add contract tests and integration tests against isolated backend DB, then physical Android testing on LAN and HTTPS staging.

**Blockers/risks:** current role screens rely heavily on demo models and UI assumptions; map those to backend response schemas before replacing behavior. Keep secure token storage and release build-time URL requirement.

## Part 3 — Live safety and operational intelligence

**Scope:** push notifications, dependable tracking/ETA, safety escalation, optimization, and production operations.

**Dependencies/order:**

1. Choose notification providers and device/browser registration model; add delivery records, retries, and user preferences.
2. Define supported foreground/background location intervals, consent, retention, and stale-location behavior; then implement mobile background delivery.
3. Define geofence/deviation rules and alert thresholds from operational requirements; build on persisted trip paths/stops.
4. Integrate supported OSRM/routing and traffic/ETA feed; identify current heuristic/demo outputs as such until measurable acceptance criteria pass.
5. Add dispatch escalation workflows and test alert acknowledgement, organization isolation, and audit trail.
6. Validate at staging with representative seeded data, then pilot with a small organization before production rollout.

## Approval boundary

These are proposed implementation parts only. No implementation is included in this audit. Start a part only after the audit findings and its scope are approved.
