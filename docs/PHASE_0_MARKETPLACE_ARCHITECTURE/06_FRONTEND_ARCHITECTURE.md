# Frontend Architecture Plan

## Principles

- Keep the existing design system and role destinations where possible; add marketplace screens as explicit new flows rather than another incompatible mock dashboard.
- Keep API authorization in FastAPI. Frontend route/tab/context checks improve navigation but do not grant access.
- Reuse current API clients and error/loading patterns; add typed schemas and contract tests before parallel client implementation.
- Keep independent driver, enterprise driver, parent and manager navigation distinct while allowing one driver identity to switch among server-authorized contexts.
- Preserve current Admin Web and Parent PWA login and existing dated booking UI until the replacement path and compatibility adapter are accepted.

## Flutter mobile app

Existing reusable pieces: GoVan-main/lib/features/shared/api_auth.dart (ApiClient, AuthService, secure token store), role_entry_screen.dart, shared theme/widgets and role_home_screen.dart. Existing auth/session is connected; transport screens still rely partly on MockTransportRepository. Do not label local state as backend-persisted.

Planned navigation:

- Auth: login → account-type signup request → independent driver signup (Phase 1.1 separate flow) → email verification pending/status → profile/document checklist → status result.
- Driver home: shared header with current context badge/switcher → independent workspace or an accepted organization workspace → assignments/listings appropriate to that context.
- Independent workspace: profile/verification, vehicles, listing, coverage/schedule/fare, requests (later phases).
- Enterprise workspace: membership details/permissions, assigned trips and scoped operational actions. Context switch fetches server contexts and selection does not confer permission.
- Parent flow (Phase 2): search-first home → filters → provider comparison/details → recurring request → arrangement status → authorized trip tracking.

First 1.1 Flutter scope is only registration, email verification status, own profile/docs metadata status and verification state. Do not integrate trip/booking mock features in that phase. Keep compact/standard width behavior, loading/empty/error states and secure token handling.

## Parent PWA and driver PWA

Reuse govan-app/src/pages/Login.jsx, api.js, PassengerDashboard.jsx, GuardianDashboard.jsx, DriverDashboard.jsx, components/PassengerLiveRoute.jsx and MapView.jsx. Current parent route/date booking screen is a legacy path, not the final revised search experience.

- Add driver verification/onboarding pages or views behind the connected API; show verification progress and never expose document object keys.
- Add a server-driven context selector to DriverDashboard. It lists only returned contexts; every request still includes an explicit context selector that backend revalidates.
- Phase 2 replaces parent dashboard priority with search by location/manual pickup, destination, schedule and comparable min/max fare; provider comparison shows verified status, generalized coverage, capacity freshness and fare basis.
- Recurring request screen chooses a verified linked child, listing, pickup/drop, service dates, recurrence days and disclosed period/fare. Arrangement history shows lifecycle and cancellation policy.
- Keep tenant/guardian API errors, empty results, stale GPS and offline queue states visible. Do not cache private provider/child data across identity changes.

Security dependency: both web API clients currently store bearer JWT in localStorage. Before production use of uploaded documents or child location, separately assess an HTTP-only same-site cookie/BFF session design, CSRF protections, CSP and XSS controls. Do not change auth transport as an unreviewed side effect of UI work.

## Admin Web and Super Admin portal

Reuse admin-web/src/pages/AdminDashboard.jsx, api.js, OrganizationsTab, UsersTab, organization review, audit components, MapView and existing status/table styles.

- Add Super Admin Providers queue/detail/review with document access through an audited temporary view, no general download links. Keep organization applications distinct from driver/provider verification.
- Add organization Fleet Manager memberships tab: invited/accepted/active/suspended/revoked, effective dates, permission templates and audit timeline. Avoid generic role dropdown grants.
- Add vehicle ownership vs assignment view: owner provider, assigned tenant, period and permission summary; existing organization vehicle view remains usable during transition.
- Add service listings after backend endpoints exist: draft/review/active/paused/closed, schedule, coverage, capacity and fare basis.
- Avoid exposing independent driver personal trips/earnings or private documents in enterprise drilldowns.

## Public marketing website

GOVAN-WEBSITE is a static landing page with config.js origins and enrollment links. Keep it as informational marketing until public API submission/discovery endpoints and production origins are validated. Do not imply verified providers, real traffic ETA or external SOS response beyond actual configuration.

## Shared UI and API contract work

Before screen work, publish contract schemas/errors from backend and generate or hand-maintain client types. Add shared states for pending verification, approval required, suspended/revoked membership, capacity unavailable, fare estimate vs provider fare, stale location, offline and generic API errors. Ensure role labels map backend passenger→student only in UI, without changing server role.

## Suggested screen reuse map

| New screen | Reuse/extend | New UI work |
|---|---|---|
| Driver signup/verification | Flutter role_entry_screen; PWA Login; Admin Login style | Independent driver path, file checklist/status, resend verification UX. |
| Provider verification queue | Admin OrganizationsTab/status components | Dedicated provider queue, redacted details and audited review actions. |
| Membership management | Admin UsersTab/member registration table | Invitations, permission template, dates, accept/revoke state timeline. |
| Driver context switch | PWA DriverDashboard; Flutter role home/header | Context badge/list and expiration/error state; no client authorization. |
| Listing management | Admin route editor/vehicle forms and design system | Provider listing, generalized coverage, schedule and fare-basis controls. |
| Parent discovery | PWA PassengerDashboard/map; Flutter shared cards | Search/filter/comparison/recurring request replacing daily booking-first priority. |
| Arrangement management | Existing booking management tables/status pills | Recurring lifecycle, policy snapshot and run history. |

No UI source was changed in this architecture phase.
