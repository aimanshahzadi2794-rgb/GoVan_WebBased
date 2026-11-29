# Backend API Audit

## Authentication and authorization

- `POST /auth/register` accepts JSON `{name,email,password,role}`; password is hashed. Public role schema includes passenger, driver, guardian, and the one-time platform administrator bootstrap. `organization_id` is rejected on public registration. Platform admin creation is guarded by bootstrap status and transaction serialization for SQLite.
- `POST /auth/login` uses OAuth2 form fields `username` (email) and `password`, returns JWT plus user. `GET /auth/me` reloads identity from bearer token.
- Password reset persists a hash of a random token and expires it after 30 minutes. The source explicitly leaves delivery to a mail provider; none is wired.
- `get_current_user` reloads the user and checks active status and organization suspension. Role dependencies separate platform and organization management. Organization-scoped queries and cross-tenant access checks are implemented.
- JWT is HS256 with 8-hour expiry. Production requires `GOVAN_SECRET_KEY`; without it, development uses an ephemeral random secret, invalidating tokens on process restart.

## Endpoint inventory by domain

| Domain | Routes (representative) | Persistence/behavior |
|---|---|---|
| Auth | `/auth/bootstrap-status`, `/register`, `/login`, `/forgot-password`, `/reset-password`, `/me` | Users, password reset tokens, JWT |
| Organizations/users | `/organizations/`, `/users/`, guardian link routes, `/drivers/` | Org/user/link records, platform/tenant role checks |
| Fleet | `/vehicles/`, status/update/summary, `/maintenance/`, `/drivers/{id}/assign` | Vehicle, driver, maintenance tables |
| Routing | `/routes/`, `/routes/{id}` | Routes and stops; metrics derived from OSRM or straight-line fallback |
| Trips | `/trips/`, start, location, path, stops, reached, end, active-for-me | Trips, locations, stop events; driver/user-scoped controls |
| Bookings | `/bookings/`, requests, management, approve/reject/cancel, driver assignments | Booking states, capacity, assignments, event notifications |
| Guardian/schools | `/guardian/passengers`, `/schools*` | Guardian relationships and imported school/profile data |
| Safety/notifications | `/alerts/`, `/alerts/mine`, resolve; `/notifications/` and read | Persisted alerts and in-app notification rows |
| Reporting/audit | `/reports/summary`, `/audit-logs/` | Aggregates and activity logs |
| Demo/dataset | `/demo/*`, synthetic import APIs | Demo/seed/simulation behavior; not production operation |

## Notable limitations and contract observations

1. Password-reset delivery is absent, making reset initiation non-actionable for normal users without an out-of-band token.
2. In-app notifications are persisted and idempotent but no push/email/SMS delivery service is configured. Delay notifications are helper logic invoked by backend operations; no independent scheduler/worker was found in inspected source.
3. Route calculation falls back to Haversine straight-line distance/time. An OSRM-compatible endpoint is optional. Traffic multipliers are explicitly simulated via environment setting.
4. Organization `verification_status` exists in the data model, but organization create/update schemas and routes do not implement an application or approval workflow.
5. The PWA calls legacy `POST /bookings/` and legacy cancel path; API marks the root create endpoint deprecated while newer request/approval lifecycle endpoints coexist.
6. Admin maintenance UI uses `/vehicles/{vehicleId}/maintenance`; the backend inventory found `/maintenance/` routes. Verify exact mount/path compatibility before relying on this UI action.
7. Full test suite was started with a fixture that points to a temporary test DB and drops/recreates only that temporary DB per test; result is recorded in `08_TEST_RESULTS.md`.

## Database/migrations

Prior repair evidence: default SQLite path is `backend/govan.db`; migrations already contained `users.is_synthetic` in revision `b85a1479640d`. Final post-repair DB was at `e28fd54a9b17` head, and `alembic check` reported no additional schema operations. This audit made no DB modifications. Full schema and counts are recorded in the database report.
