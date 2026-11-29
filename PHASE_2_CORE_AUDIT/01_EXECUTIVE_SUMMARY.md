# GoVan Core Features Audit — Executive Summary

**Audit date:** 2026-11-29
**Scope:** `backend`, `admin-web`, `govan-app` PWA, `GoVan-main` Flutter, and `GOVAN-WEBSITE`.
**Method:** read-only source tracing from interface through client calls and FastAPI routes to SQLAlchemy persistence; safe automated checks only. No source code or database was changed.

## Overall assessment

GoVan has a substantial working backend and a functional React admin portal/PWA integration in source. The backend exposes authentication, organization and fleet management, routes, trips, bookings, guardian links, tracking, alerts, notifications, reports, maintenance, and dataset/demo endpoints. Recent backend tests and database-repair checks provide positive evidence for auth, organization, booking, tracking, and migration compatibility. However, there was no production/live end-to-end validation during this audit.

The most material product gap is that the Flutter app authenticates against the backend, but its role home screens use `MockTransportRepository` and fixed demo records. Flutter transport actions therefore do not reach the backend or persist. The React PWA does make backend calls for transport actions, but it stores bearer tokens in browser localStorage and is a separate web client, not evidence that Flutter transport flows work.

Public organization enrollment is also incomplete: the static website CTA opens the admin portal’s Organizations tab, which requires an existing platform-admin session. The API permits only platform admins to create organizations. There is no public organization application, approval queue, or organization-manager onboarding flow.

Other confirmed gaps include reset-password token delivery (the backend creates and stores reset tokens but has no mail delivery provider), no push-notification delivery, and routing/traffic behavior that is OSRM-configurable with a straight-line fallback and explicitly simulated traffic multipliers rather than live prediction.

## Priorities

1. **P0 — Make the mobile transport app real:** replace the Flutter role dashboard’s in-memory repository with backend repositories and verify student, guardian, and driver workflows end to end.
2. **P0 — Close organization onboarding:** define an application/approval and manager-account provisioning flow; the current website link is admin-only.
3. **P1 — Production readiness:** deploy HTTPS API and configured web origins, remove browser token exposure where feasible, add password-reset delivery, and define push/background tracking infrastructure.
4. **P1 — Validate deployment behavior:** direct-route refresh, CORS, mobile network reachability, deployment URLs, and real device/browser E2E need a staging environment.
5. **P2 — Advanced safety/optimization:** robust ETA/deviation/geofence behavior, operational alert escalation, and validated optimization/prediction models.

## Evidence and limitations

- Backend full suite run during this audit: **97 passed**, using isolated temporary SQLite fixture DBs. Prior focused auth + organization tests had **13 passed**.
- Prior Flutter checks: `flutter analyze --no-pub` reported no issues and `test/auth_and_entry_test.dart` had **5 passed**. These cover auth/API adapter behavior, not device transport E2E. Physical-device testing was not performed.
- Prior SQLite repair verification: configured DB was `backend/govan.db`, the existing migration chain already included `users.is_synthetic`, the DB ended at Alembic head `e28fd54a9b17`, and records were preserved across the repair (counts in `06_DATABASE_AND_INTEGRATION_AUDIT.md`). No DB access or migration was performed for this audit.
- React build/lint commands were attempted but Node could not resolve a path under `C:\Users\Hp` due to sandbox `EPERM`; this is an environment limitation, not a build result.
- No live website-to-admin click-through, external provider, physical-device, or production deployment test was performed during this audit.

## Proposed implementation parts (approval required before implementation)

1. **Part 1 — Onboarding and production foundation:** public organization application/approval and manager provisioning, deployment URL/CORS/env configuration, auth session validation, reset-email delivery, and staging smoke checks.
2. **Part 2 — Mobile core operations:** Flutter API repositories and real student/guardian/driver flows for bookings, assignments, trip operations, profiles, and persisted account state; compatibility tests against backend contracts.
3. **Part 3 — Live safety and operations:** reliable tracking/ETA/deviation behavior, push notification delivery, SOS escalation, reporting/observability, and validated optimization features.

This audit does not authorize implementation. Await explicit approval of the audit and chosen part before changing application source.
