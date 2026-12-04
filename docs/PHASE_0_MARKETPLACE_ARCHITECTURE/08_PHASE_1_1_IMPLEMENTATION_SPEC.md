# Phase 1.1 Implementation Specification

Status: design proposal, not supervisor-approved or implemented. This specification is bounded to independent driver identity, email confirmation, profile/document submission and Super Admin verification. It does not add listings, membership, fare, booking, GPS, payment or marketplace search.

## 1. Objective and compatibility boundary

Allow a person to create one GoVan driver identity without selecting an organization, confirm control of the email, submit a minimal driver profile and protected license/identity evidence, and receive a Super Admin verification decision. The same User identity may later own an independent provider and accept enterprise memberships.

Preserve current behavior:

- Existing POST /auth/register continues rejecting driver and manager role creation through its generic public flow.
- Existing POST /auth/member-signup and manager member approval continue to create organization-scoped member accounts; no implicit switch to independent provider.
- Organization application email verification, approval gate, Fleet Manager provisioning/activation, JWT issuance, strict bootstrap token, legacy-admin denial and existing `User.organization_id` semantics remain intact.
- Legacy driver accounts without a new independent DriverProfile continue using their existing login and organization-scoped APIs. New marketplace endpoints require new verification state.
- New registration never accepts role, organization_id, provider_id, verification status, reviewer, or permission from the client.

## 2. Proposed state model

User remains the single login identity, role driver, organization_id NULL for a newly independent driver. DriverProfile has onboarding state: email_pending → profile_incomplete → pending_review → changes_requested → pending_review → verified; terminal/review outcomes rejected or suspended. TransportProvider for the independent user has pending_verification/verified/rejected/suspended public status. Driver document state: submitted → accepted/rejected/expired/replaced.

Email verification and identity/license review are separate signals. Provider publication is prohibited in Phase 1.1 even after driver verification; listing approval comes in Phase 1.3. Driver review must not grant organization membership, manager role or unrelated trip access.

## 3. Data model and migration proposal

### DriverProfile

- user_id INTEGER PK/FK users.id ON DELETE RESTRICT; one-to-one identity.
- onboarding_status VARCHAR with CHECK over the states above.
- email_verified_at nullable UTC timestamp.
- profile_submitted_at, reviewed_at nullable timestamps.
- reviewed_by_user_id nullable FK users.id; reviewer_status reason code only, not sensitive narrative.
- created_at, updated_at timestamps; optimistic version integer.
- Index onboarding_status + created_at; reviewer/status index if queue requires it.

Use existing User.name/email/phone fields as the initial personal identity; do not duplicate name, email or password. Additional licence fields already on User are legacy; do not expand them as the authoritative document record.

### TransportProvider

- id INTEGER PK.
- provider_type VARCHAR CHECK: independent_driver or organization.
- owner_user_id nullable FK users.id UNIQUE; organization_id nullable FK organizations.id UNIQUE.
- CHECK exactly one of owner_user_id and organization_id is non-NULL.
- status/verification_status strings with CHECK; verified_at/by nullable; created_at/updated_at.
- Phase 1.1 creates only independent_driver with owner_user_id; organization provider linkage is later and reviewed.
- Index status + created_at. Never auto-create an organization provider for each old organization during this migration.

### DriverVerificationDocument metadata

- id INTEGER PK; driver_user_id FK users.id; document_type controlled enum string; object_key private/non-public; content_sha256; uploaded_at; expires_at nullable; state CHECK; reviewed_by_user_id/reviewed_at; reason_code; replaced_by_id nullable self-FK; version.
- Unique document version identity where appropriate; indexes driver_user_id + state and expiry.
- Do not put raw document bytes, public URLs, ID numbers or full reviewer notes in ordinary API response/audit JSON. Exact documents, encryption, storage region, retention and retrieval role require approval before implementation.

### DriverEmailVerificationToken

- id INTEGER PK; user_id FK users.id; token_hash CHAR(64) UNIQUE; expires_at, used_at, revoked_at, created_at UTC.
- Index (user_id, purpose/state) for resend/revoke; unique token hash.
- Hash raw high-entropy tokens using existing hash_action_token helper. Do not reuse OrganizationApplicationToken because its application_id is required and allowed purpose set is organization-specific.

### Email normalization and existing data gate

User.email has a unique column but is not shown as case-insensitive unique. New registrations should normalize email to lowercase and login should compare case-insensitively. Before adding a unique index on lower(email), scan all existing User rows for case-fold collisions. If any exist, stop migration and request explicit account-owner resolution; never auto-merge or deactivate rows. Add the functional unique index only after zero collisions and dialect support are proven. This is a mandatory rollout blocker, not a silent cleanup migration.

### Migration order

One Alembic revision directly after current head f3a7c9d2e610 adds the new tables and email index only after preflight. Keep existing tables/columns untouched. Test fresh install and current-head disposable copy in SQLite and PostgreSQL. No migration was created/run in Phase 0.

## 4. Proposed endpoint contract

### POST /auth/drivers/register

Public, rate-limited. JSON: name, email, password, phone; any consent/version field is pending D-20 approval. Reject unknown fields such as role, org/provider IDs, verification state. Normalize email; validate email/password; perform case-insensitive existing identity lookup; do not create a duplicate. In one transaction create User(driver, no organization_id), DriverProfile(email_pending), independent TransportProvider(pending_verification) and hashed verification token/outbox action. Send verification through configured email adapter.

Response: 202 generic message indicating that instructions will be sent if the request can proceed. Do not reveal whether an account exists. No JWT/token is returned. If email delivery is not configured, do not claim it was sent; use generic delivery status policy from existing email_service and expose an operational failure only without account enumeration. Error: 422 invalid payload, 429 throttled, 503 unavailable persistence/storage. Audit event driver.registration_requested contains actor=null, correlation id and non-sensitive result only.

### POST /auth/drivers/verify-email

Public JSON: token. Look up hash, enforce expiry/unspent/unrevoked and transactionally set DriverProfile.email_verified_at and status profile_incomplete; mark token used and revoke sibling verification tokens. Return only verified boolean and next step. Invalid/expired/reused token returns generic 400/410. Audit event driver.email_verified references user ID, never raw token.

### POST /auth/drivers/verification-resend

Public JSON: email. Return same 202 message for unknown, existing legacy, already verified, throttled and eligible identities according to approved anti-enumeration policy. For eligible pending profiles, revoke old unused tokens, create hashed token and send via configured provider. Apply account/IP cooldown in a shared limiter for multi-worker deployment; current in-process limiter alone is not a production-wide throttle. Audit only event type and result class, not email/token in public logs.

### GET /drivers/me/onboarding

Authenticated driver. Return own onboarding state, fields needed, email verified flag, document type/status/expiry date and provider verification status; omit object_key, raw evidence, reviewer private note. 401 unauthenticated; 403 other role; 404 where profile not owned.

### PATCH /drivers/me/profile

Authenticated driver, own profile only. Request: approved profile fields such as phone, service city/area label, license expiry if policy accepts; no email/role/org/status/reviewer. Validate length/format and audit meaningful changes. Profile completeness transition to pending_review occurs only on explicit submit after required fields/docs present.

### POST /drivers/me/verification-documents

Authenticated driver with verified email. Multipart or approved secure upload flow: document_type and file; response contains document id/type/status/expiry metadata only. Validate type, size, content signature, malware scan and expiry according to approved checklist. Save to private approved object storage and record key/digest; no static serving. Until storage design/provider is approved, endpoint cannot be considered production-ready. 413 oversized, 415 invalid type, 422 invalid fields, 503 storage failure. Store no partially orphaned DB row if object write fails; use staged upload/finalize with cleanup policy if necessary.

### POST /drivers/me/verification-submission

Authenticated owner. Request: profile version and document IDs. Validate all required fields and accepted document types, then set pending_review atomically. Reject guessed/foreign document IDs. Return redacted review status. Audit driver.verification_submitted.

### GET /admin/providers?kind=independent_driver&status=pending_verification

Super Admin only via require_super_admin; paginated queue. Return minimum fields and redacted metadata. Legacy admin receives 403. Never expose personal account password/token or document bytes. Audit queue view if required by final policy.

### GET /admin/providers/{id} and POST /admin/providers/{id}/review

Super Admin only. Review request: decision approve/reject/request_changes/suspend/reactivate, reason_code, optional safe note, expected version. Validate legal state transitions, email verified, required documents reviewed and reviewer policy. On approve, atomically mark DriverProfile and TransportProvider verified/reviewed; do not create a membership or listing. On reject/request_changes set state and notify owner without exposing internal notes. On suspend deny new independent operational privileges and notify owner. 404 missing, 409 stale/invalid state, 422 bad decision. Audit actor, provider id, action, timestamp and reason code; never document content.

## 5. Authorization changes

- Keep `require_super_admin()` as the sole reviewer gate; do not use generic admin role.
- Add `require_verified_independent_driver` for future marketplace/listing operations; do not broaden existing `require_role("driver")` on legacy endpoints in Phase 1.1.
- `get_current_user` may block login only for newly registered driver profiles whose email_verified_at is NULL. Legacy drivers without a DriverProfile retain previous login behavior. After email verification, driver may log in to see onboarding status, but cannot list, accept work or access an org absent membership.
- Existing login exact-case lookup should be made case-insensitive only after collision preflight. Keep OAuth form fields and JWT schema unchanged.
- Super Admin bootstrap token, first-admin serialization, approved email gate for organizations and account provisioning remain unchanged.

## 6. Proposed files

Modify only in a later approved implementation:

- backend/app/models.py: new DriverProfile, TransportProvider, DriverVerificationDocument, DriverEmailVerificationToken.
- backend/app/schemas.py: registration, verify, onboarding, document metadata, review schemas.
- backend/app/routers/driver_onboarding.py: public enrollment/verification and self-owned status/document handlers.
- backend/app/routers/provider_admin.py: Super Admin queue/detail/review.
- backend/app/routers/auth.py: guarded new-driver email login check; preserve existing contracts.
- backend/app/main.py: include routers.
- backend/app/email_service.py: template/send action using configured provider; no plaintext token logging.
- backend/app/deps.py: verified-driver dependency for future independent routes only.
- backend/alembic/versions/<new revision>: additive migration chained from f3a7c9d2e610.
- backend/tests/test_driver_onboarding.py and focused additions to auth/tenant tests.
- govan-app/src/pages/Login.jsx and onboarding views; GoVan-main/lib/features/shared/api_auth.dart and role_entry_screen.dart; Admin Web provider review view.

Exact UI scope depends on approved screen priority. No Flutter transport marketplace API is part of this 1.1 slice.

## 7. Acceptance criteria

1. Valid driver can register with no organization field and cannot choose any administrative role.
2. Exactly one User identity and one DriverProfile/provider identity are created; duplicate or case-variant email cannot create a second account.
3. New driver cannot get an operational JWT before email verification; expired/reused token is rejected and verification is one-use.
4. Verified driver can view own onboarding state and submit approved documents; another driver cannot fetch/replace them; Super Admin can review through audited protected path.
5. Only Super Admin may approve/reject; legacy admin, manager, driver and public caller cannot review.
6. Provider/driver state gates future independent listing; email verified alone does not mean identity verified.
7. Existing parent/passenger/driver login, organization member signup/approval, org application verification/approval, Fleet Manager activation and bootstrap tests remain unchanged/passing.
8. No raw token, password, document bytes/object key or sensitive personal data appears in logs/API response. Email status is not misrepresented as real delivery.
9. Existing rows/table counts preserved by disposable migration; email collision preflight blocks unsafe unique index migration.
10. PostgreSQL and SQLite migration/test paths pass; concurrent same-email requests result in one identity.

## 8. Explicit out-of-scope items and blockers

No independent listings, enterprise membership, context switch, vehicle ownership, parent search, recurring arrangements, payment, AI or public marketing update. No driver auto-verification, auto-promotion, account merge, or accepted-member backfill. Before implementation, obtain D-02–D-04, D-22–D-24 decisions, storage/provider decision, anti-enumeration/email behavior, verified document checklist and collision scan result.
