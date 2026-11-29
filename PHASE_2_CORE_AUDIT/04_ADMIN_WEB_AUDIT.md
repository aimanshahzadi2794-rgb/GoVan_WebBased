# Admin Web Audit

## Startup, routes, and session

- `src/main.jsx` mounts existing React `App` under `BrowserRouter`.
- `App.jsx` uses the root route and redirects unmatched routes to `/`; `/?tab=organizations` is consumed by `AdminDashboard` as tab selection. Direct load depends on hosting fallback to `index.html`.
- Login checks `/auth/bootstrap-status`; first platform admin can register, then login. Further platform users are managed through the admin system. Organization-manager signup is not public.
- `api.js` posts login as form-encoded `username`/`password`, stores `govan_token` and `govan_user` in localStorage, and `currentUser()` trusts the cached user JSON at startup. No `/auth/me` revalidation occurs in App bootstrap; backend still enforces bearer tokens and roles for API requests.
- Role gate allows admin, super_admin, organization_admin, and fleet_manager. Non-management roles receive a portal-only message.
- Logout clears both localStorage entries. There is no observed refresh token; failed 401 requests do not centrally clear cached identity.

## Feature trace

The dashboard requests vehicles, drivers, routes, trips, alerts, fleet summary, users, and organizations. It exposes vehicle CRUD/status and maintenance history, driver-to-vehicle assignment, route/stop management, trip creation/history/map/path/stop events, booking-related user/guardian tooling, reports, organizations, alerts, and audit logs. It polls dashboard data every six seconds. API calls generally use the shared bearer-token helper.

The organization tab is administrative CRUD. It does not create applications for public organizations or support approval/onboarding. The GoVan website CTA’s `/?tab=organizations` target can only succeed for an authenticated platform admin; an unauthenticated visitor sees login first.

## Confirmed issues / unknowns

- **Security:** bearer token and identity are stored in localStorage, where injected script can access them. No refresh-token/session revocation mechanism is visible.
- **Session correctness:** cached user is trusted until API calls fail; startup does not fetch `/auth/me`.
- **Hosting:** BrowserRouter requires SPA rewrite configuration to support a direct route refresh. There is no non-root page route today, but query tab refresh still needs deployment check.
- **Maintenance path:** UI path appears inconsistent with backend route inventory; confirm with OpenAPI or live request before marking complete.
- **Build/lint:** attempts could not start Node because sandbox denied `C:\Users\Hp` path resolution (`EPERM`). No code was modified to work around it.

## Classification

Management flows are **implemented but unverified** in this audit. Organization self-service onboarding is **partially implemented**. Login/org tests passed in the prior focused backend run; no admin browser E2E was run in this audit.
