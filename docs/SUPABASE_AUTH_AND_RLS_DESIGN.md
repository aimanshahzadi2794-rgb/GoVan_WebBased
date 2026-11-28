# GoVan Authentication and RLS Design

**Status:** Current-state audit plus proposed future design; no auth provider, SQL policy, credential, or database setting was changed.
**Classification:** `CURRENT` = verified implementation; `PROPOSED` = recommended future state; `UNKNOWN` = repository evidence is insufficient.

## 1. Current authentication implementation

**CURRENT:** `backend/app/auth.py` uses Passlib bcrypt for server-side password hashing, `python-jose` JWT encoding/decoding, HS256 and `GOVAN_SECRET_KEY`. Access tokens contain integer user ID as `sub`, a role claim and an eight-hour expiry. When no configured secret exists outside production, the app generates an ephemeral key and warns; when `GOVAN_ENV=production`, startup fails unless `GOVAN_SECRET_KEY` is configured.

`POST /auth/register`, `POST /auth/login`, `GET /auth/me`, `POST /auth/forgot-password`, and `POST /auth/reset-password` are implemented in `backend/app/routers/auth.py`. Registration rejects user-supplied organization IDs; manager roles are excluded by the public request schema; initial platform admin creation is allowed only before an admin exists. Login checks account and organization active status. `get_current_user()` decodes the token then reloads current DB user and current role/status, so a stale token role claim does not grant the old role.

Password-reset tokens are random, stored hashed, single use and 30-minute expiry. **CURRENT gap:** no outbound mail sender/link generation/delivery is present in backend code; only a generic response is returned. Resetting password does not invalidate already-issued access tokens, which can remain valid to expiry because no token revocation/version is checked. There are no refresh tokens, MFA, provider OAuth, session listing or revocation endpoint.

**CURRENT client risk:** React applications keep bearer tokens in `localStorage`. Flutter has no API auth and instead persists email/password values in GetStorage for its local demo. Do not carry that Flutter storage model into integrated auth. Browser storage is exposed to successful same-origin script injection; harden against XSS and revisit web session storage before production.

## 2. Recommendation for Supabase Auth

**PROPOSED:** Do not combine a database move with identity replacement. Use Option B first: keep FastAPI as the sole login/authz/business boundary and move SQLAlchemy to PostgreSQL. Then decide whether Supabase Auth offers enough value to justify user/password/session migration.

If adopting Supabase Auth later:

1. Supabase Auth authenticates identity; FastAPI remains the business API and performs application authorization. Flutter and React may use Supabase Auth SDKs to obtain a session, but send the access token to FastAPI as a bearer token.
2. FastAPI validates JWT signature against the configured Supabase project's trusted signing keys/JWKS (or the documented asymmetric signing setup), issuer, audience, expiry, not-before and expected subject. Cache signing keys with rotation support. Do not accept arbitrary `role`/`organization_id` supplied by a client or unsigned/custom token.
3. Map immutable Supabase `sub` UUID to a local application profile. Prefer a stable `auth_user_id` UUID column unique on `users` while retaining current integer PKs for a staged migration. The profile's active state, approved application role, organization membership and GuardianLink records remain server-managed. Role claims can accelerate token decisions only if issued from trusted server-controlled claims and are revalidated for sensitive actions; do not put mutable tenant membership in client-editable metadata.
4. Treat the Supabase JWT `role` used for Postgres grants as distinct from GoVan app roles. Never grant client `service_role` or embed service-role/secret keys in React/Flutter bundles.
5. Keep direct Data API access disabled for application tables unless a separately reviewed RLS-first design is completed. RLS is a second boundary, not a reason to remove FastAPI ownership and authorization checks.

Do not assume current HS256 tokens are compatible with Supabase tokens. They are signed by a different key/issuer/audience and their claims differ. After an auth cutover, old GoVan tokens should be rejected by FastAPI using a strict issuer/key allowlist. If maintaining a temporary dual validator is necessary, use explicit issuer/key separation, a short dated migration window and telemetry; do not use a permissive fallback.

## 3. Existing user/password migration choices

**CURRENT:** The database stores bcrypt hash strings in `users.hashed_password`; the plaintext password is not needed to move the current identity system to PostgreSQL. Flutter's local demo passwords in GetStorage are a separate unsafe client-side store, not server accounts and not portable credentials.

**PROPOSED options if Supabase Auth is later selected:**

- First check whether the then-current Supabase Auth import path supports the exact hash format/cost in the database. Verify using a test account in an isolated project before promising seamless migration.
- If supported, import verified password hashes using an approved secure process and map accounts to stable UUIDs. Never write hashes, reset tokens or raw passwords to logs or source control.
- If not supported, migrate identities and issue password-reset invitations; require users to establish a new Supabase credential. Do not store recoverable plaintext or send temporary passwords.
- Prevent email collision/account takeover by verifying existing email ownership and controlling provider account linking. Preserve active/disabled state, verified-email state and audit history explicitly.
- The current app has no implemented reset email delivery, so resolve that lifecycle regardless of provider.

`UNKNOWN`: actual user account count, verification state, hash formats among all production-like data, and whether user data exists beyond local demo databases. No Supabase account or project was inspected or created.

## 4. Roles, tenants and authorization boundaries

**CURRENT app roles:** `super_admin`, legacy `admin`, `organization_admin`, `fleet_manager`, `driver`, `passenger`, `guardian`. `admin` and `super_admin` both have platform-wide helper scope. Organization and fleet managers often share permissions. The backend user row is authoritative for current roles; role and tenant changes are manager/platform-admin APIs. Organization assignment and approval flows for public driver/guardian signup remain a provisioning gap.

**PROPOSED identity mapping:**

- One active application membership record per user for the current schema; add a separate membership table only if multiple organizations or multiple roles per person are an explicit requirement.
- Store app role and organization membership in protected server tables, not Supabase `user_metadata` or local app storage.
- `guardian_links(guardian_id, passenger_id)` is the only authoritative guardian-to-child relationship. Validate both roles, same organization and link activity at creation and use. Current table has uniqueness but no active/revoked status or audit columns; add lifecycle fields if required.
- Driver assignment uses manager-created `Trip.driver_id` and route/organization scope. Driver requests must prove `trip.driver_id == authenticated user` on every trip operation; never accept client-provided driver/vehicle assignment as authority.
- Platform-admin APIs remain distinct from tenant-manager APIs. Avoid mapping legacy `admin` to a broader role without explicit policy review.

## 5. Proposed RLS posture and examples

### Recommended initial posture

**PROPOSED:** In Option B, FastAPI connects through a private server database connection and is the only application data access path. RLS can be added as database defense in depth after connection identity propagation is designed. Do not enable direct client access by copying Supabase JWTs or service keys into frontend apps. If PostgREST/Supabase client access is enabled, ensure every policy's `auth.uid()` maps to a trusted application UUID and test policies as anon, authenticated, manager, driver, guardian and service roles.

In a backend-only DB connection, Postgres does not automatically know which end user is making a FastAPI request. A shared DB login may bypass RLS if it owns tables or has `BYPASSRLS`. To make RLS effective, use a non-owner runtime role without bypass privileges, force RLS on sensitive tables, set a transaction-local verified user UUID from FastAPI after token validation, and ensure every transaction resets context/connection state safely. Only trusted backend code may set this value. Never derive it from an unverified request field.

Illustrative SQL policy shapes below are **examples only**, not executable instructions and not a complete deployable schema. Adapt names and use helper functions reviewed for recursion, grants and query plans.

```sql
-- Example: users may see their own profile; guardians only see linked children.
-- Application profile maps app_users.auth_user_id to auth.uid().
create policy guardian_reads_linked_passenger
on app_users for select to authenticated
using (
  exists (
    select 1
    from guardian_links gl
    join app_users g on g.id = gl.guardian_id
    where gl.passenger_id = app_users.id
      and g.auth_user_id = auth.uid()
      and g.organization_id = app_users.organization_id
      and g.role = 'guardian'
      and app_users.role = 'passenger'
  )
);
```

```sql
-- Example shape: a guardian reads only bookings of a same-tenant linked child.
create policy guardian_reads_linked_child_bookings
on bookings for select to authenticated
using (
  exists (
    select 1
    from guardian_links gl
    join app_users g on g.id = gl.guardian_id
    join app_users p on p.id = gl.passenger_id
    join routes r on r.id = bookings.route_id
    where gl.passenger_id = bookings.passenger_id
      and g.auth_user_id = auth.uid()
      and g.organization_id = p.organization_id
      and r.organization_id = p.organization_id
      and g.role = 'guardian'
      and p.role = 'passenger'
  )
);
```

For platform/Fleet Manager policies, use trusted server-managed application memberships and a validated tenant context. Prevent clients from inserting/updating their own role, organization, trip driver, vehicle assignment or GuardianLink. A policy based only on user-supplied `organization_id` is unsafe.

## 6. RLS policy matrix (target)

| Data | Parent / Guardian | Driver | Fleet Manager | Super Admin |
|---|---|---|---|---|
| Own profile | Own row only; guardian link list for self. | Own profile only. | Own profile and authorized organization roster. | Platform user administration with audit; minimize PII. |
| Child/passenger profile | Only passenger linked by valid GuardianLink; same organization. Expose minimum fields. | Only manifest/passenger details on an assigned active trip and only fields needed to perform that trip. | Same-organization passenger data only for operations; minimize sensitive fields. | Authorized platform administration; aggregate analytics should avoid child-level identity/location. |
| Bookings | Own passenger booking or linked-child booking after server verifies link; no other guardian/tenant booking or pickup details. | No broad booking list; only assigned trip manifest if a separately authorized feature exists. | Same-organization booking operations. | Platform aggregate; child-level drill-down only for a documented support/safety reason and audited. |
| Routes/stops | Published/eligible routes visible within own tenant; no unapproved cross-tenant route. | Routes for assigned trips only. | Manage own organization routes/stops. | Cross-tenant administrative operations with explicit platform authorization. |
| Trips/live GPS/path | Only active trip for own passenger/linked child with valid booking; do not expose full history without purpose. | Only own assigned trips; write location only while active. | Own organization trips, operational detail. | Platform-wide aggregate by default; sensitive operational access should be narrow and audited. |
| Vehicles/driver assignments | No private fleet roster; only safe display fields relevant to booked service. | Assigned vehicle/trip details only; cannot assign self or change vehicle. | Manage organization vehicles and assignments. | Platform administration, with audit. |
| Guardian links | Read only links where current user is guardian; cannot create or edit. | No access unless an operational manifest supplies minimum needed data. | Manage links for same organization; validate roles/org and audit changes. | Platform support/administration with audit. |
| Alerts/notifications | Own/linked-child notifications and own SOS. | Own trip SOS and operational notices. | Same-org safety queue. | Aggregate safety indicators; detailed incident access only if policy grants it. |
| Audit logs | No access. | No general access. | Same-organization permitted operational audit. | Authorized platform audit. |

RLS is row-level only: API response schemas must still redact columns such as password hashes, reset tokens, child contact/home coordinates and audit details. RLS cannot make an overbroad response safe.

## 7. Authorization invariants to enforce in FastAPI

**PROPOSED (and partly CURRENT):** Keep checks in the business service even with RLS.

- Guardian action: authenticated guardian → active GuardianLink → passenger role and same org → requested booking/trip belongs to passenger → linked route/trip organization matches. Recheck on each request; cached child selection is only UI state.
- Driver action: authenticated driver → exact assigned trip → trip is in allowed status → route and vehicle are from authorized organization → GPS/event write is attributed to server-authenticated driver. Client cannot self-assign trip/vehicle.
- Fleet Manager action: active manager membership → exact organization scope → requested record belongs to same tenant through its parent chain → mutation audited. Never trust a client-supplied organization filter as a permission.
- Super Admin action: explicit platform-only dependency, separate from organization manager dependency. Minimize child-level details and log sensitive access.
- Role/org changes: privileged endpoint, input allowlist, audit event, and session policy so demoted/deactivated users lose access promptly.
- Booking capacity: transactionally safe domain invariant; do not treat an RLS policy or UI availability as reservation control.

## 8. RLS risks and tests required before direct client access

- PostgreSQL table owners, superusers and roles with `BYPASSRLS` can bypass policies unless configured carefully; force RLS where appropriate and keep privileged keys server-only.
- Nested subqueries across users/guardian links can recurse through RLS. Use carefully reviewed security-definer helpers with fixed search path and minimal grants only if needed.
- Policy tests must use realistic JWT claims, forged organization IDs, stale role claims, cross-tenant IDs, unlinked child IDs, revoked links, inactive users, reassigned drivers and inactive organizations.
- Test both SELECT and INSERT/UPDATE/DELETE `USING` and `WITH CHECK` behavior. Ensure grants do not independently allow access that policy authors did not consider.
- Test pool reuse/transaction-local identity cleanup to prevent one request's tenant context leaking to the next connection user.
- Keep application response minimization and audit logging; RLS does not replace either.

## 9. Secret management and sessions

**PROPOSED:** Store database URL/password, JWT validation configuration, SMTP provider key and any service-role/secret key in backend deployment secret storage. Never commit real values to `.env.example`, app source, CI output or browser/mobile bundles. Rotate current `GOVAN_SECRET_KEY` with an explicit token invalidation plan; do not reuse it as the Supabase JWT key or DB password. Use separate staging and production secrets/projects.

On auth provider cutover, reject old GoVan token issuers after a scheduled transition; force reauthentication/reset as needed. For the current custom JWT system, add a revocation/session version strategy or short-lived access token plus refresh rotation before relying on rapid account disablement. For Supabase Auth, validate revocation/session expectations against the chosen JWT/session setup; a signed access token may remain valid until expiry even after a server-side account action unless FastAPI checks current account state, as it currently does for local users.

## 10. Readiness summary

- **CURRENT:** FastAPI auth/RBAC exists and is the shared authority for current React clients.
- **CURRENT:** Flutter has no backend integration and stores local demo password values in GetStorage.
- **CURRENT:** GuardianLink and driver trip ownership checks exist in core APIs, but no RLS/Supabase Auth exists.
- **PROPOSED:** Retain FastAPI auth in the first PostgreSQL migration (Option B); map current role/org records there; add RLS only with a real end-user database identity context and least-privilege DB role.
- **UNKNOWN:** Whether Supabase hash import can accept all real current hash formats and whether any production-grade identity dataset exists; verify before selecting a migration method.

## Sources checked for current plan statements

Supabase plan limits are time-sensitive. Official pages checked 2026-11-25: [pricing](https://supabase.com/pricing), [Realtime limits](https://supabase.com/docs/guides/realtime/limits), [project pausing](https://supabase.com/docs/guides/platform/free-project-pausing), and [database backups](https://supabase.com/docs/guides/platform/backups). Re-check current terms at implementation time.
